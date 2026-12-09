import hmac
import logging
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from .auth import ADMINS, digest, settings, tenant
from .db import audit, scope, transaction

router = APIRouter()
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
MUTATION = "/api/stores/{workspace}/integrations/telegram"
WEBHOOK = "/api/webhooks/telegram/"


class ProviderError(Exception):
    def __init__(self, uncertain=False, retry_after=None):
        self.uncertain = uncertain
        self.retry_after = retry_after


class Chat(BaseModel):
    id: int
    type: str
    first_name: str = ""


class TelegramMessage(BaseModel):
    message_id: int
    chat: Chat
    text: str | None = None
    message_thread_id: int | None = None


class Update(BaseModel):
    message: TelegramMessage | None = None


def telegram_api(bot, method, payload=None):
    try:
        # Telegram uses the bot token in the request URL. Suppress HTTP client URL logs.
        response = httpx.post(
            f"https://api.telegram.org/bot{bot.token}/{method}", json=payload or {},
            timeout=httpx.Timeout(12,connect=5), trust_env=False,
        )
        data = response.json()
    except (httpx.HTTPError,ValueError):
        raise ProviderError(uncertain=True) from None
    if not isinstance(data,dict):
        raise ProviderError(uncertain=True)
    if response.is_success and data.get("ok") is True and "result" in data:
        return data["result"]
    params = data.get("parameters") or {}
    retry = params.get("retry_after") if isinstance(params,dict) and response.status_code == 429 else None
    if type(retry) is not int or not 1 <= retry <= 86400:
        retry = None
    raise ProviderError(uncertain=response.status_code>=500,retry_after=retry)


def provider(request):
    return getattr(request.app.state,"telegram_provider",telegram_api)


def bot_for(config, workspace):
    return config.telegram.get(workspace)


@router.get(MUTATION)
def status(request: Request, workspace: UUID):
    with tenant(request,workspace,ADMINS) as (conn,_):
        bot = bot_for(settings(request),workspace)
        row = conn.execute("SELECT state,bot_id,checked_at FROM telegram_status").fetchone()
        if not bot:
            return {"state":"unconfigured","ready":False}
        return {**(row or {"state":"disconnected"}),"ready":settings(request).origin.startswith("https://")}


def set_status(conn,workspace,bot_id,state):
    conn.execute(
        """INSERT INTO telegram_status(tenant_id,bot_id,state) VALUES (%s,%s,%s)
           ON CONFLICT (tenant_id) DO UPDATE SET bot_id=excluded.bot_id,state=excluded.state,checked_at=now()""",
        (workspace,bot_id,state),
    )


def synchronize(request, workspace, connect):
    config = settings(request)
    bad = False
    with tenant(request,workspace,ADMINS) as (conn,actor):
        bot = bot_for(config,workspace)
        if not bot or (connect and not config.origin.startswith("https://")):
            raise HTTPException(409,"Configure a Telegram bot and HTTPS origin before connecting")
        # Serialize administrative changes to the same bot. Always use a dedicated bot.
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,5809))",(str(workspace),))
        conn.execute("SET LOCAL idle_in_transaction_session_timeout='90s'")
        client = provider(request)
        url = config.origin+WEBHOOK+str(workspace)
        try:
            if connect:
                profile = client(bot,"getMe")
                if profile.get("id") != bot.id or profile.get("is_bot") is not True:
                    raise ProviderError()
                current = client(bot,"getWebhookInfo")
                if current.get("url") not in ("",url):
                    raise HTTPException(409,"This bot already uses a different webhook. Use a dedicated bot.")
                if client(bot,"setWebhook",{"url":url,"secret_token":bot.secret,
                                            "allowed_updates":["message"],"max_connections":8}) is not True:
                    raise ProviderError()
                if client(bot,"getWebhookInfo").get("url") != url:
                    raise ProviderError()
            else:
                current = client(bot,"getWebhookInfo")
                if current.get("url") not in ("",url):
                    raise HTTPException(409,"This bot uses a different webhook")
                if client(bot,"deleteWebhook",{"drop_pending_updates":False}) is not True:
                    raise ProviderError()
                if client(bot,"getWebhookInfo").get("url"):
                    raise ProviderError()
        except (ProviderError,AttributeError,TypeError):
            bad = True
        state = "error" if bad else ("connected" if connect else "disconnected")
        set_status(conn,workspace,bot.id,state)
        audit(conn,actor,"telegram."+state,workspace)
    if bad:
        raise HTTPException(502,"Telegram did not confirm the webhook change")
    return {"state":state}


@router.post(MUTATION+"/connect")
def connect(request: Request, workspace: UUID):
    return synchronize(request,workspace,True)


@router.post(MUTATION+"/disconnect")
def disconnect(request: Request, workspace: UUID):
    return synchronize(request,workspace,False)


@router.post(WEBHOOK+"{workspace}",include_in_schema=False)
def telegram_update(data: Update, request: Request, workspace: UUID):
    from .inbox import Message, add_message, conversation
    config = settings(request)
    bot = bot_for(config,workspace)
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token","").encode("utf-8")
    if not bot or not hmac.compare_digest(supplied,bot.secret.encode("ascii")):
        raise HTTPException(403,"Webhook authentication failed")
    message = data.message
    if (not message or not message.text or message.chat.type!="private" or message.message_thread_id
            or not 0 < message.chat.id < 2**63 or not 0 < message.message_id < 2**63):
        return {"handled":False}
    body = message.text.replace("\x00","").strip()[:4000]
    if not body:
        return {"handled":False}
    with transaction(config.database_url) as conn:
        scope(conn,workspace)
        if not conn.execute(
            """SELECT 1 FROM telegram_status CROSS JOIN stores
               WHERE state='connected' AND bot_id=%s AND NOT suspended""",(bot.id,),
        ).fetchone():
            raise HTTPException(503,"Telegram connection is unavailable")
        # Serialize the first interaction with a private chat even if several webhooks arrive together.
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,7162))",
                     (f"{workspace}:{message.chat.id}",))
        found = conn.execute("SELECT id FROM conversations WHERE telegram_peer=%s AND telegram_bot_id=%s",(message.chat.id,bot.id)).fetchone()
        if not found:
            name = message.chat.first_name.replace("\x00","").strip()[:100] or "Telegram customer"
            customer = conn.execute("INSERT INTO customers(name) VALUES (%s) RETURNING id",(name,)).fetchone()
            found = conn.execute(
                """INSERT INTO conversations(customer_id,visitor_hash,channel,telegram_peer,telegram_bot_id)
                   VALUES (%s,%s,'telegram',%s,%s) RETURNING id""",
                (customer["id"],digest(uuid4().hex+uuid4().hex),message.chat.id,bot.id),
            ).fetchone()
            audit(conn,None,"telegram.conversation",found["id"])
        conversation_id = found["id"]
        current = conversation(conn,conversation_id,lock=True)
        key = uuid5(NAMESPACE_URL,f"telegram:{bot.id}:{message.chat.id}:{message.message_id}")
        add_message(conn,conversation_id,Message(body=body,request_id=key),"customer",current)
    return {"handled":True}


def send_one(config, workspace, client=telegram_api):
    bot = bot_for(config,workspace)
    with transaction(config.database_url) as conn:
        scope(conn,workspace)
        # Telegram offers no idempotency key. A crashed attempt is ambiguous and is never auto-resubmitted.
        expired = conn.execute(
            """UPDATE messages SET delivery_state='unknown',send_after=NULL
               WHERE delivery_state='sending' AND send_after<=now() RETURNING id"""
        ).fetchall()
        if not bot or not conn.execute(
            """SELECT 1 FROM telegram_status CROSS JOIN stores
               WHERE state='connected' AND bot_id=%s AND NOT suspended""",(bot.id,),
        ).fetchone():
            return bool(expired)
        item = conn.execute(
            """SELECT m.id,m.body,m.send_attempts,c.telegram_peer FROM messages m
               JOIN conversations c ON c.tenant_id=m.tenant_id AND c.id=m.conversation_id
               WHERE c.telegram_bot_id=%s AND m.delivery_state='queued' AND m.send_after<=now()
               AND NOT EXISTS (SELECT 1 FROM messages earlier
                   WHERE earlier.conversation_id=m.conversation_id AND earlier.sequence<m.sequence
                     AND earlier.delivery_state IN ('sending','queued'))
               ORDER BY m.sequence FOR UPDATE OF m SKIP LOCKED LIMIT 1""",(bot.id,)
        ).fetchone()
        if not item:
            return bool(expired)
        conn.execute(
            """UPDATE messages SET delivery_state='sending',send_after=now()+interval '2 minutes',
               send_attempts=send_attempts+1 WHERE id=%s""",(item["id"],),
        )
    message_id, retry = None, None
    try:
        result = client(bot,"sendMessage",{"chat_id":item["telegram_peer"],"text":item["body"]})
        message_id = result.get("message_id") if isinstance(result,dict) else None
        if type(message_id) is not int or not 0 < message_id < 2**63:
            raise ProviderError(uncertain=True)
        state = "sent"
    except ProviderError as error:
        retry = error.retry_after if item["send_attempts"]<3 else None
        state = "queued" if retry else ("unknown" if error.uncertain else "failed")
        message_id = None
    with transaction(config.database_url) as conn:
        scope(conn,workspace)
        conn.execute(
            """UPDATE messages SET delivery_state=%s,telegram_message=%s,
               send_after=CASE WHEN %s THEN now()+make_interval(secs=>%s) ELSE NULL END
               WHERE id=%s AND delivery_state='sending'""",
            (state,message_id,bool(retry),retry or 0,item["id"]),
        )
        audit(conn,None,"telegram.message."+state,item["id"])
    return True
