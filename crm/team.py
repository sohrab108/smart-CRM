import re
import secrets
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StringConstraints
from typing import Annotated

from .auth import ADMINS, Email, check_rate, digest, identity, settings, tenant
from .db import audit, scope, transaction

router = APIRouter(prefix="/api/stores/{workspace}")
SUMMARY = "id,email,role,state,expires_at,created_at"


class Invite(BaseModel):
    email: Email
    role: Literal["admin", "sales", "support"]


class Accept(BaseModel):
    token: Annotated[str, StringConstraints(min_length=43, max_length=43, pattern=r"^[A-Za-z0-9_-]+$")]


def actor_role(conn, actor):
    return conn.execute("SELECT role FROM memberships WHERE user_id=%s", (actor,)).fetchone()["role"]


@router.post("/invites", status_code=201)
def invite(data: Invite, request: Request, workspace: UUID):
    check_rate(request,"invites",25)
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",data.email):
        raise HTTPException(422,"Enter a valid email")
    token = secrets.token_urlsafe(32)
    with tenant(request,workspace,ADMINS) as (conn,actor):
        conn.execute("SELECT id FROM stores FOR UPDATE")
        if data.role == "admin" and actor_role(conn,actor) != "owner":
            raise HTTPException(403,"Only the workspace owner can invite an admin")
        exists = conn.execute(
            "SELECT 1 FROM memberships m JOIN users u ON u.id=m.user_id WHERE u.email=%s", (data.email,),
        ).fetchone()
        if exists:
            raise HTTPException(409,"This address already belongs to a workspace member")
        conn.execute(
            "UPDATE invitations SET state='revoked' WHERE email=%s AND state='pending'", (data.email,),
        )
        row = conn.execute(
            f"""INSERT INTO invitations(email,role,token_hash,expires_at)
                VALUES (%s,%s,%s,now()+interval '48 hours') RETURNING {SUMMARY}""",
            (data.email,data.role,digest(token)),
        ).fetchone()
        audit(conn,actor,"team.invite",row["id"])
    return {**row,"url":settings(request).origin+f"/#invite={workspace}.{token}"}


@router.get("/invites")
def invites(request: Request, workspace: UUID):
    with tenant(request,workspace,ADMINS) as (conn,_):
        return conn.execute(f"SELECT {SUMMARY} FROM invitations ORDER BY created_at DESC,id LIMIT 50").fetchall()


@router.delete("/invites/{invite_id}")
def revoke(request: Request,workspace: UUID,invite_id: UUID):
    with tenant(request,workspace,ADMINS) as (conn,actor):
        conn.execute("SELECT id FROM stores FOR UPDATE")
        row = conn.execute("SELECT role,state FROM invitations WHERE id=%s",(invite_id,)).fetchone()
        if not row or row["state"] != "pending":
            raise HTTPException(404,"Pending invitation not found")
        if row["role"] == "admin" and actor_role(conn,actor) != "owner":
            raise HTTPException(403,"Only the owner can revoke an admin invitation")
        conn.execute("UPDATE invitations SET state='revoked' WHERE id=%s",(invite_id,))
        audit(conn,actor,"team.invite.revoke",invite_id)
    return {"revoked":True}


@router.post("/invites/accept")
def accept(data: Accept,request: Request,workspace: UUID):
    check_rate(request,"invite-accept",20)
    with transaction(settings(request).database_url) as conn:
        user = identity(conn,request)
        scope(conn,workspace)
        store = conn.execute("SELECT id,suspended FROM stores FOR UPDATE").fetchone()
        if not store or store["suspended"]:
            raise HTTPException(404,"Invitation is unavailable")
        row = conn.execute(
            """SELECT id,role FROM invitations WHERE token_hash=%s AND email=%s
               AND state='pending' AND expires_at>now()""", (digest(data.token),user["email"]),
        ).fetchone()
        if not row:
            raise HTTPException(404,"Invitation is invalid, expired, or issued to a different email")
        conn.execute(
            "INSERT INTO memberships(user_id,role) VALUES (%s,%s) ON CONFLICT (tenant_id,user_id) DO NOTHING",
            (user["id"],row["role"]),
        )
        conn.execute("UPDATE invitations SET state='accepted' WHERE id=%s",(row["id"],))
        audit(conn,user["id"],"team.join",row["id"])
    return {"tenant_id":workspace}


@router.delete("/members/{member_id}")
def remove_member(request: Request,workspace: UUID,member_id: UUID):
    with tenant(request,workspace,ADMINS) as (conn,actor):
        conn.execute("SELECT id FROM stores FOR UPDATE")
        member = conn.execute("SELECT role FROM memberships WHERE user_id=%s FOR UPDATE",(member_id,)).fetchone()
        if not member:
            raise HTTPException(404,"Member not found")
        if member["role"] == "owner" or (member["role"] == "admin" and actor_role(conn,actor) != "owner"):
            raise HTTPException(403,"Your role cannot remove this member")
        for table in ("conversations","tasks"):
            conn.execute(f"UPDATE {table} SET assigned_to=NULL WHERE assigned_to=%s",(member_id,))
        conn.execute("DELETE FROM memberships WHERE user_id=%s",(member_id,))
        audit(conn,actor,"team.member.remove",member_id)
    return {"removed":True}
