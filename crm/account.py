import hashlib
import hmac
import smtplib
import ssl
from email.message import EmailMessage
from typing import Annotated, Literal
from uuid import UUID, uuid4

from argon2.exceptions import VerificationError
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StringConstraints

from .auth import Email, check_rate, hasher, settings
from .db import transaction

router = APIRouter(prefix="/api/account")
Purpose = Literal["verify", "reset"]


class LinkRequest(BaseModel):
    email: Email
    purpose: Purpose


class Redemption(BaseModel):
    account_link: UUID
    signature: Annotated[str, StringConstraints(min_length=64,max_length=64,pattern=r"^[a-f0-9]+$")]
    purpose: Purpose
    password: Annotated[str, StringConstraints(min_length=12,max_length=128)]


def mint(conn, user_id, purpose):
    follows = "48 hours" if purpose == "verify" else "30 minutes"
    conn.execute(
        """INSERT INTO account_links(user_id,purpose,expires_at)
           VALUES (%s,%s,now()+%s::interval)""", (user_id,purpose,follows),
    )


def signed_link(config, link):
    value = f"{link['purpose']}.{link['id']}"
    signature = hmac.new(config.mail.signing_key.encode(), value.encode(), hashlib.sha256).hexdigest()
    return value, signature


@router.get("/capabilities")
def capabilities(request: Request):
    config = settings(request)
    return {"email":config.mail is not None,"requires_verification":config.require_email_verification}


@router.post("/links",status_code=202)
def request_link(data: LinkRequest,request: Request):
    config = settings(request)
    if config.mail is None:
        raise HTTPException(503,"Account email is not configured")
    check_rate(request,"account-email",8,600)
    with transaction(config.database_url) as conn:
        user = conn.execute(
            "SELECT id,verified_at FROM users WHERE email=%s FOR UPDATE",(data.email,),
        ).fetchone()
        eligible = user and (bool(user["verified_at"]) == (data.purpose=="reset"))
        if eligible:
            cooling = conn.execute(
                """SELECT 1 FROM account_links WHERE user_id=%s AND purpose=%s AND consumed_at IS NULL
                   AND expires_at>=now()+(CASE WHEN %s='verify' THEN interval '47 hours 59 minutes'
                         ELSE interval '29 minutes' END) LIMIT 1""",
                (user["id"],data.purpose,data.purpose),
            ).fetchone()
            if not cooling:
                mint(conn,user["id"],data.purpose)
    return {"status":"requested"}


@router.post("/redeem")
def redeem(data: Redemption,request: Request):
    config = settings(request)
    check_rate(request,"account-redeem",15,300)
    if config.mail is None:
        raise HTTPException(503,"Account email is not configured")
    _, expected = signed_link(config,{"id":data.account_link,"purpose":data.purpose})
    if not hmac.compare_digest(data.signature,expected):
        raise HTTPException(404,"Account link is invalid or expired")
    replacement = hasher.hash(data.password) if data.purpose=="reset" else None
    with transaction(config.database_url) as conn:
        row = conn.execute(
            """SELECT user_id FROM account_links WHERE id=%s AND purpose=%s
               AND expires_at>now() AND consumed_at IS NULL""",(data.account_link,data.purpose),
        ).fetchone()
        if not row:
            raise HTTPException(404,"Account link is invalid or expired")
        user_id = row["user_id"]
        # Serialize concurrent redemptions and link issuance on the account row.
        user = conn.execute("SELECT password_hash FROM users WHERE id=%s FOR UPDATE",(user_id,)).fetchone()
        if data.purpose=="verify":
            try:
                hasher.verify(user["password_hash"],data.password)
            except VerificationError:
                raise HTTPException(404,"Account link or password is incorrect") from None
        claim = conn.execute(
            """UPDATE account_links SET consumed_at=now() WHERE id=%s AND consumed_at IS NULL
               AND expires_at>now() RETURNING id""",(data.account_link,),
        ).fetchone()
        if not claim:
            raise HTTPException(404,"Account link was already used")
        conn.execute(
            "UPDATE account_links SET consumed_at=now() WHERE user_id=%s AND purpose=%s AND consumed_at IS NULL",
            (user_id,data.purpose),
        )
        if data.purpose=="reset":
            conn.execute("UPDATE users SET password_hash=%s WHERE id=%s",(replacement,user_id))
            conn.execute("DELETE FROM sessions WHERE user_id=%s",(user_id,))
        else:
            conn.execute("UPDATE users SET verified_at=coalesce(verified_at,now()) WHERE id=%s",(user_id,))
    return {"status":"complete"}


def smtp_send(config, link):
    mail = config.mail
    value, signature = signed_link(config,link)
    url = f"{config.origin}/#account={value}.{signature}"
    verification = link["purpose"] == "verify"
    message = EmailMessage()
    message["From"] = mail.sender
    message["To"] = link["email"]
    message["Subject"] = "Verify your Smart CRM email" if verification else "Reset your Smart CRM password"
    message.set_content(
        f"Use this one-time Smart CRM link:\n\n{url}\n\n"
        "You can ignore this email if you did not request it."
    )
    with smtplib.SMTP_SSL(mail.host,mail.port,timeout=10,context=ssl.create_default_context()) as smtp:
        smtp.login(mail.username,mail.password)
        smtp.send_message(message)


def process_email(config, sender=smtp_send):
    if config.mail is None:
        return False
    lease = uuid4()
    with transaction(config.database_url) as conn:
        row = conn.execute(
            """SELECT l.id,l.purpose,u.email,l.mail_attempts FROM account_links l JOIN users u ON u.id=l.user_id
               WHERE l.mail_state IN ('queued','leased') AND l.due_at<=now()
               AND l.expires_at>now() AND l.consumed_at IS NULL
               ORDER BY l.due_at,l.id FOR UPDATE OF l SKIP LOCKED LIMIT 1"""
        ).fetchone()
        if not row:
            return False
        if row["mail_attempts"]>=3:
            conn.execute("UPDATE account_links SET mail_state='failed' WHERE id=%s",(row["id"],))
            return True
        conn.execute(
            """UPDATE account_links SET mail_state='leased',mail_attempts=mail_attempts+1,lease_id=%s,
               due_at=now()+interval '3 minutes' WHERE id=%s""",(lease,row["id"]),
        )
    try:
        sender(config,row)
        state = "sent"
    except (smtplib.SMTPException,OSError):
        state = "queued" if row["mail_attempts"]<2 else "failed"
    with transaction(config.database_url) as conn:
        conn.execute(
            """UPDATE account_links SET mail_state=%s,lease_id=NULL,due_at=now()+interval '2 minutes'
               WHERE id=%s AND lease_id=%s""",(state,row["id"],lease),
        )
    return True
