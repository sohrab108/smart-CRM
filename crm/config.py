import json
import os
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit
from uuid import UUID


@dataclass(frozen=True)
class Mail:
    host: str
    port: int
    username: str
    password: str = field(repr=False)
    sender: str
    signing_key: str = field(repr=False)


@dataclass(frozen=True)
class TelegramBot:
    id: int
    token: str = field(repr=False)
    secret: str = field(repr=False)


def telegram_bots(raw):
    try:
        entries = json.loads(raw)
        bots, ids, secrets = {}, set(), set()
        for key,value in entries.items():
            token,secret = value["token"],value["secret"]
            if not re.fullmatch(r"[0-9]{1,16}:[A-Za-z0-9_-]{20,100}",token):
                raise ValueError()
            if not re.fullmatch(r"[A-Za-z0-9_-]{32,256}",secret):
                raise ValueError()
            bot_id = int(token.split(":",1)[0])
            workspace = UUID(key)
            if not bot_id or bot_id in ids or secret in secrets or workspace in bots:
                raise ValueError()
            bots[workspace] = TelegramBot(bot_id,token,secret)
            ids.add(bot_id)
            secrets.add(secret)
        return bots
    except (AttributeError,KeyError,TypeError,ValueError):
        raise RuntimeError("TELEGRAM_BOTS_JSON must map distinct workspaces to unique bot tokens and webhook secrets") from None


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    origin: str
    secure_cookies: bool = True
    max_upload: int = 8 * 1024 * 1024
    ai_api_key: str = field(default="", repr=False)
    ai_model: str = ""
    mail: Mail | None = None
    require_email_verification: bool = False
    telegram: dict[UUID,TelegramBot] = field(default_factory=dict,repr=False)
    ai_provider: str = "openai"
    telegram_token_key: str = field(default="",repr=False)

    @classmethod
    def from_env(cls):
        origin = os.environ.get("APP_ORIGIN", "http://127.0.0.1:8000").rstrip("/")
        parsed = urlsplit(origin)
        secure = os.environ.get("APP_INSECURE_LOCAL") != "1"
        if not parsed.hostname or any((parsed.path,parsed.query,parsed.fragment,parsed.username,parsed.password)):
            raise RuntimeError("APP_ORIGIN must be a bare origin")
        if secure and parsed.scheme != "https":
            raise RuntimeError("HTTPS is required unless APP_INSECURE_LOCAL=1")
        if not secure and (parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost", "::1")):
            raise RuntimeError("Insecure cookies are limited to a loopback HTTP origin")
        max_upload = int(os.environ.get("MAX_UPLOAD_BYTES",8*1024*1024))
        if not 1024 <= max_upload <= 16*1024*1024:
            raise RuntimeError("MAX_UPLOAD_BYTES is outside the supported range")
        mail = None
        if os.getenv("SMTP_HOST"):
            mail = Mail(os.environ["SMTP_HOST"],int(os.getenv("SMTP_PORT","465")),
                        os.environ["SMTP_USERNAME"],os.environ["SMTP_PASSWORD"],
                        os.environ["SMTP_FROM"],os.environ["APP_ACCOUNT_SECRET"])
            if len(mail.signing_key)<32 or not all((mail.username,mail.password,mail.sender)):
                raise RuntimeError("SMTP configuration or APP_ACCOUNT_SECRET is incomplete")
        required = os.getenv("REQUIRE_EMAIL_VERIFICATION", "1" if secure else "0") == "1"
        if required and mail is None:
            raise RuntimeError("Email verification requires SMTP and an account signing secret")
        provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
        if provider not in ("openai", "gemini"):
            raise RuntimeError("AI_PROVIDER must be openai or gemini")
        prefix = "GEMINI" if provider == "gemini" else "OPENAI"
        telegram_key = os.getenv("TELEGRAM_TOKEN_KEY", "")
        if telegram_key and not re.fullmatch(r"[0-9a-fA-F]{64}", telegram_key):
            raise RuntimeError("TELEGRAM_TOKEN_KEY must be a 64-character hexadecimal secret")
        return cls(
            database_url=os.environ["DATABASE_URL"],origin=origin,secure_cookies=secure,
            max_upload=max_upload,ai_api_key=os.environ.get(prefix+"_API_KEY",""),
                        ai_model=os.environ.get(prefix+"_MODEL",""),mail=mail,require_email_verification=required,
            telegram=telegram_bots(os.getenv("TELEGRAM_BOTS_JSON","{}") or "{}"),
            ai_provider=provider, telegram_token_key=telegram_key,
        )
