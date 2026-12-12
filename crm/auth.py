import hashlib
import re
import secrets
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, HTTPException, Request, Response
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, StringConstraints

from .db import audit, scope, transaction

router = APIRouter(prefix="/api")
hasher = PasswordHasher(time_cost=3, memory_cost=32768, parallelism=2)
dummy_hash = hasher.hash(secrets.token_hex(24))
SESSION = "crm_session"
SESSION_SECONDS = 7 * 24 * 3600
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Credentials(BaseModel):
    email: Email
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class Registration(Credentials):
    name: Name


class StoreInput(BaseModel):
    name: Name
    locale: Literal["en", "fa"] = "en"


class StoreUpdate(StoreInput):
    chat_enabled: bool
    ai_enabled: bool


def settings(request):
    return request.app.state.settings


def digest(secret):
    return hashlib.sha256(secret.encode("utf-8")).digest()


def check_rate(request, kind, limit, period=60):
    # Use the actual peer address. The deployment proxy must be trusted explicitly.
    address = request.client.host if request.client else "unknown"
    bucket = f"{kind}:{digest(address).hex()[:32]}"
    now = int(time.time())
    with transaction(settings(request).database_url) as conn:
        row = conn.execute(
            """INSERT INTO rate_windows(bucket,window_start) VALUES (%s,%s)
               ON CONFLICT (bucket,window_start) DO UPDATE SET hits=rate_windows.hits+1
               RETURNING hits""", (bucket, now - now % period),
        ).fetchone()
    if row["hits"] > limit:
        raise HTTPException(429, "Too many requests. Try again shortly.", headers={"Retry-After": str(period)})


def identity(conn, request):
    token = request.cookies.get(SESSION, "")
    if not token or len(token) > 128:
        raise HTTPException(401, "Sign in to continue")
    user = conn.execute(
        """SELECT u.id,u.name,u.email,u.verified_at FROM sessions s JOIN users u ON u.id=s.user_id
           WHERE s.token_hash=%s AND s.expires_at>now()""", (digest(token),),
    ).fetchone()
    if not user:
        raise HTTPException(401, "Session expired")
    if settings(request).require_email_verification and not user["verified_at"]:
        raise HTTPException(401, "Verify your email before signing in")
    user.pop("verified_at")
    return user


@contextmanager
def tenant(request, tenant_id, allowed=None):
    with transaction(settings(request).database_url) as conn:
        user = identity(conn, request)
        conn.execute("SELECT set_config('crm.actor_id',%s,true)", (str(user["id"]),))
        membership = conn.execute(
            "SELECT role FROM memberships WHERE user_id=%s AND tenant_id=%s",
            (user["id"], tenant_id),
        ).fetchone()
        if not membership:
            raise HTTPException(404, "Workspace not found")
        conn.execute("SELECT set_config('crm.actor_id','',true)")
        scope(conn, tenant_id)
        store = conn.execute("SELECT suspended FROM stores").fetchone()
        if not store:
            raise HTTPException(404, "Workspace not found")
        if store["suspended"]:
            raise HTTPException(403, "Workspace suspended")
        if allowed and membership["role"] not in allowed:
            raise HTTPException(403, "Your role cannot perform this action")
        yield conn, user["id"]


ADMINS = ("owner", "admin")
SALES = (*ADMINS, "sales")
SUPPORT = (*ADMINS, "support")
ALL = (*SALES, "support")


def issue_session(conn, request, response, user_id):
    previous = request.cookies.get(SESSION, "")
    if previous and len(previous) <= 128:
        conn.execute("DELETE FROM sessions WHERE token_hash=%s", (digest(previous),))
    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(seconds=SESSION_SECONDS)
    conn.execute(
        "INSERT INTO sessions(token_hash,user_id,expires_at) VALUES (%s,%s,%s)",
        (digest(token), user_id, expires),
    )
    response.set_cookie(
        SESSION, token, max_age=SESSION_SECONDS, httponly=True,
        secure=settings(request).secure_cookies, samesite="lax",
    )


@router.post("/register", status_code=201)
def register(data: Registration, request: Request, response: Response):
    check_rate(request, "register", 8)
    if len(data.password) < 12 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data.email):
        raise HTTPException(422, "Enter a valid email and a password of at least 12 characters")
    password_hash = hasher.hash(data.password)
    try:
        with transaction(settings(request).database_url) as conn:
            user = conn.execute(
                "INSERT INTO users(email,name,password_hash) VALUES (%s,%s,%s) RETURNING id,name,email",
                (data.email, data.name, password_hash),
            ).fetchone()
            config = settings(request)
            if config.mail:
                from .account import mint
                mint(conn, user["id"], "verify")
            if not config.require_email_verification:
                issue_session(conn, request, response, user["id"])
        return {**user,"verification_required":config.require_email_verification}
    except UniqueViolation:
        if settings(request).require_email_verification:
            return {"verification_required": True}
        raise HTTPException(409, "This email is already registered") from None


@router.post("/login")
def login(data: Credentials, request: Request, response: Response):
    check_rate(request, "login", 12)
    with transaction(settings(request).database_url) as conn:
        user = conn.execute(
            "SELECT id,name,email,password_hash,verified_at FROM users WHERE email=%s FOR SHARE", (data.email,),
        ).fetchone()
        try:
            hasher.verify(user["password_hash"] if user else dummy_hash, data.password)
        except VerificationError:
            raise HTTPException(401, "Email or password is incorrect") from None
        if not user:
            raise HTTPException(401, "Email or password is incorrect")
        if settings(request).require_email_verification and not user["verified_at"]:
            raise HTTPException(403, "Verify your email before signing in")
        issue_session(conn, request, response, user["id"])
        del user["password_hash"], user["verified_at"]
    return user


@router.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(SESSION, "")
    if token and len(token) <= 128:
        with transaction(settings(request).database_url) as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash=%s", (digest(token),))
    response.delete_cookie(SESSION, httponly=True, secure=settings(request).secure_cookies, samesite="lax")
    return {"signed_out": True}


@router.get("/me")
def me(request: Request):
    with transaction(settings(request).database_url) as conn:
        user = identity(conn, request)
        conn.execute("SELECT set_config('crm.actor_id',%s,true)", (str(user["id"]),))
        memberships = conn.execute(
            "SELECT tenant_id,role FROM memberships WHERE user_id=%s ORDER BY created_at",
            (user["id"],),
        ).fetchall()
        stores = []
        for membership in memberships:
            scope(conn, membership["tenant_id"])
            store = conn.execute("SELECT tenant_id,name,locale,suspended FROM stores").fetchone()
            if store:
                stores.append({**store, "role": membership["role"]})
    return {"user": user, "stores": stores}


@router.post("/stores", status_code=201)
def create_store(data: StoreInput, request: Request):
    check_rate(request, "create-store", 12)
    with transaction(settings(request).database_url) as conn:
        user = identity(conn, request)
        workspace = conn.execute("INSERT INTO workspaces DEFAULT VALUES RETURNING id").fetchone()
        scope(conn, workspace["id"])
        store = conn.execute(
            "INSERT INTO stores(name,locale) VALUES (%s,%s) RETURNING tenant_id,name,locale",
            (data.name, data.locale),
        ).fetchone()
        conn.execute("INSERT INTO memberships(user_id,role) VALUES (%s,'owner')", (user["id"],))
        audit(conn, user["id"], "store.create", workspace["id"])
    return {**store, "role": "owner"}


@router.get("/stores/{workspace}")
def read_store(request: Request, workspace: UUID):
    with tenant(request, workspace) as (conn, _):
        store = conn.execute("SELECT name,locale,chat_enabled,ai_enabled FROM stores").fetchone()
    config = settings(request)
    return {**store, "ai_configured": bool(config.ai_api_key and config.ai_model)}


@router.put("/stores/{workspace}")
def update_store(data: StoreUpdate, request: Request, workspace: UUID):
    config = settings(request)
    with tenant(request, workspace, ADMINS) as (conn, actor):
        if data.ai_enabled and not (config.ai_api_key and config.ai_model):
            raise HTTPException(409, "Configure an AI provider before enabling AI drafts")
        store = conn.execute(
            """UPDATE stores SET name=%s,locale=%s,chat_enabled=%s,ai_enabled=%s
               RETURNING name,locale,chat_enabled,ai_enabled""",
            (data.name,data.locale,data.chat_enabled,data.ai_enabled),
        ).fetchone()
        audit(conn, actor, "store.update", workspace)
    return {**store, "ai_configured": bool(config.ai_api_key and config.ai_model)}
