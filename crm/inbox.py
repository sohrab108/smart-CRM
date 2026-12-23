import re
from contextlib import contextmanager
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, StringConstraints
from psycopg.errors import ForeignKeyViolation, UniqueViolation

from .auth import ALL, Name, check_rate, digest, settings, tenant
from .db import audit, scope, transaction
from .workflows import enqueue

router = APIRouter(prefix="/api/stores/{workspace}")
Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
MESSAGE = "id,sender,body,sequence,created_at,delivery_state"


class Visitor(BaseModel):
    name: Name


class Message(BaseModel):
    body: Body
    request_id: UUID


class Reply(Message):
    internal: bool = False


class ConversationUpdate(BaseModel):
    status: Literal["open", "waiting", "closed"]
    ai_paused: bool
    assigned_to: UUID | None = None


@contextmanager
def public_chat(request, workspace):
    token = request.headers.get("authorization", "")
    if not re.fullmatch(r"Bearer [a-f0-9]{64}", token):
        raise HTTPException(401, "Chat session required")
    with transaction(settings(request).database_url) as conn:
        scope(conn, workspace)
        store = conn.execute("SELECT name,locale,chat_enabled,suspended FROM stores").fetchone()
        if not store or not store["chat_enabled"] or store["suspended"]:
            raise HTTPException(404, "Website chat is unavailable")
        yield conn, digest(token[7:])


@router.get("/chat/info")
def chat_info(request: Request, workspace: UUID):
    with transaction(settings(request).database_url) as conn:
        scope(conn, workspace)
        store = conn.execute("SELECT name,locale FROM stores WHERE chat_enabled AND NOT suspended").fetchone()
    if not store:
        raise HTTPException(404, "Website chat is unavailable")
    return store


@router.post("/chat/conversations", status_code=201)
def start_chat(data: Visitor, request: Request, workspace: UUID):
    check_rate(request, "chat-start", 15)
    try:
        with public_chat(request, workspace) as (conn, visitor):
            prior = conn.execute("SELECT id FROM conversations WHERE visitor_hash=%s", (visitor,)).fetchone()
            if prior:
                return prior
            customer = conn.execute("INSERT INTO customers(name) VALUES (%s) RETURNING id", (data.name,)).fetchone()
            conversation = conn.execute(
                "INSERT INTO conversations(customer_id,visitor_hash) VALUES (%s,%s) RETURNING id",
                (customer["id"], visitor),
            ).fetchone()
            audit(conn, None, "chat.start", conversation["id"])
            return conversation
    except UniqueViolation:
        with public_chat(request, workspace) as (conn, visitor):
            return conn.execute("SELECT id FROM conversations WHERE visitor_hash=%s", (visitor,)).fetchone()


def conversation(conn, conversation_id, visitor=None, lock=False):
    query = "SELECT id,status,ai_paused,customer_id,assigned_to,channel,telegram_bot_id FROM conversations WHERE id=%s"
    args = [conversation_id]
    if visitor is not None:
        query += " AND visitor_hash=%s"
        args.append(visitor)
    if lock:
        query += " FOR UPDATE"
    row = conn.execute(query, args).fetchone()
    if not row:
        raise HTTPException(404, "Conversation not found")
    return row


def messages(conn, conversation_id, before, guest=False):
    return conn.execute(
        f"""SELECT * FROM (
             SELECT {MESSAGE} FROM messages WHERE conversation_id=%s
             AND sequence<%s AND (NOT %s OR sender<>'note')
             ORDER BY sequence DESC LIMIT 100
            ) recent ORDER BY sequence""", (conversation_id, before, guest),
    ).fetchall()


def add_message(conn, conversation_id, data, sender, current):
    prior = conn.execute(
        f"SELECT {MESSAGE} FROM messages WHERE conversation_id=%s AND request_id=%s",
        (conversation_id,data.request_id),
    ).fetchone()
    if prior:
        if prior["sender"] != sender or prior["body"] != data.body:
            raise HTTPException(409, "Message request ID has already been used")
        return prior
    if current["status"] == "closed" and sender == "agent":
        raise HTTPException(409, "Reopen this conversation before replying")
    queued = current["channel"] == "telegram" and sender == "agent"
    row = conn.execute(
        f"""INSERT INTO messages(conversation_id,sender,body,request_id,delivery_state,send_after,created_at)
           VALUES (%s,%s,%s,%s,%s,CASE WHEN %s THEN now() ELSE NULL END,clock_timestamp()) RETURNING {MESSAGE}""",
        (conversation_id,sender,data.body,data.request_id,"queued" if queued else "local",queued),
    ).fetchone()
    conn.execute(
        """UPDATE conversations SET updated_at=now(),
           status=CASE WHEN %s='customer' THEN 'open' ELSE status END WHERE id=%s""",
        (sender,conversation_id),
    )
    if sender == "customer":
        enqueue(conn, "chat.message", row["id"], current["customer_id"])
    return row


@router.get("/chat/conversations/{conversation_id}")
def chat_history(request: Request, workspace: UUID, conversation_id: UUID,
                 before: Annotated[int, Query(ge=1, le=9223372036854775807)] = 9223372036854775807):
    with public_chat(request, workspace) as (conn, visitor):
        current = conversation(conn, conversation_id, visitor)
        return {"status": current["status"], "messages": messages(conn, conversation_id, before, guest=True)}


@router.post("/chat/conversations/{conversation_id}/messages", status_code=201)
def chat_message(data: Message, request: Request, workspace: UUID, conversation_id: UUID):
    check_rate(request, "chat-send", 35)
    with public_chat(request, workspace) as (conn, visitor):
        current = conversation(conn, conversation_id, visitor, lock=True)
        return add_message(conn, conversation_id, data, "customer", current)


@router.get("/conversations")
def list_inbox(request: Request, workspace: UUID, q: Annotated[str, Query(max_length=200)] = "",
               status: Literal["", "open", "waiting", "closed"] = "",
               offset: Annotated[int, Query(ge=0, le=10000)] = 0):
    with tenant(request, workspace, ALL) as (conn, _):
        return conn.execute(
            """SELECT v.id,v.channel,v.status,v.updated_at,c.name AS customer,
                 (SELECT body FROM messages m WHERE m.conversation_id=v.id AND m.sender<>'note'
                  ORDER BY sequence DESC LIMIT 1) AS latest
               FROM conversations v JOIN customers c ON c.tenant_id=v.tenant_id AND c.id=v.customer_id
               WHERE (%s='' OR v.status=%s) AND (%s='' OR position(lower(%s) in lower(c.name))>0 OR EXISTS
                 (SELECT 1 FROM messages m WHERE m.conversation_id=v.id AND position(lower(%s) in lower(m.body))>0))
               ORDER BY v.updated_at DESC,v.id LIMIT 50 OFFSET %s""", (status,status,q,q,q,offset),
        ).fetchall()


@router.get("/conversations/{conversation_id}")
def inbox_detail(request: Request, workspace: UUID, conversation_id: UUID,
                 before: Annotated[int, Query(ge=1, le=9223372036854775807)] = 9223372036854775807):
    with tenant(request, workspace, ALL) as (conn, _):
        current = conversation(conn, conversation_id)
        customer = conn.execute("SELECT id,name FROM customers WHERE id=%s", (current["customer_id"],)).fetchone()
        drafts = conn.execute(
            """SELECT id,body,citations,handoff,created_at FROM ai_drafts
               WHERE conversation_id=%s AND state='ready' ORDER BY created_at DESC,id LIMIT 1""",
            (conversation_id,),
        ).fetchone()
        return {**current, "customer": customer, "messages": messages(conn, conversation_id, before), "draft": drafts}


@router.post("/conversations/{conversation_id}/messages", status_code=201)
def agent_message(data: Reply, request: Request, workspace: UUID, conversation_id: UUID):
    with tenant(request, workspace, ALL) as (conn, actor):
        current = conversation(conn, conversation_id, lock=True)
        if current["channel"] == "telegram" and not data.internal:
            from .telegram import bot_for
            bot = bot_for(settings(request),workspace,conn)
            if not bot or bot.id != current["telegram_bot_id"] or not conn.execute(
                "SELECT 1 FROM telegram_status WHERE state='connected' AND bot_id=%s",(bot.id,),
            ).fetchone():
                raise HTTPException(409,"Connect Telegram before sending replies")
        row = add_message(conn, conversation_id, data, "note" if data.internal else "agent", current)
        audit(conn, actor, "inbox.note" if data.internal else "inbox.reply", row["id"])
        return row


@router.patch("/conversations/{conversation_id}")
def update_inbox(data: ConversationUpdate, request: Request, workspace: UUID, conversation_id: UUID):
    try:
        with tenant(request, workspace, ALL) as (conn, actor):
            current = conversation(conn, conversation_id, lock=True)
            result = conn.execute(
                """UPDATE conversations SET status=%s,ai_paused=%s,assigned_to=%s,updated_at=now()
                  WHERE id=%s RETURNING id,status,ai_paused,assigned_to""",
                (data.status,data.ai_paused,data.assigned_to,conversation_id),
            ).fetchone()
            audit(conn, actor, "inbox.handoff" if data.ai_paused and not current["ai_paused"] else "inbox.update", conversation_id)
            return result
    except ForeignKeyViolation:
        raise HTTPException(422, "Assignee must be a member of this workspace") from None


@router.get("/members")
def members(request: Request, workspace: UUID):
    with tenant(request, workspace) as (conn, _):
        return conn.execute(
            """SELECT u.id,u.name,m.role FROM memberships m JOIN users u ON u.id=m.user_id
               ORDER BY u.name,u.id"""
        ).fetchall()
