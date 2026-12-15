from contextlib import asynccontextmanager
from pathlib import Path
import re

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg import DataError, OperationalError
from starlette.concurrency import run_in_threadpool

from . import auth
from .config import Settings
from .db import check_runtime

STATIC = Path(__file__).resolve().parent / "static"
MUTATIONS = {"POST", "PUT", "PATCH", "DELETE"}


def create_app(config=None):
    config = config or Settings.from_env()
    @asynccontextmanager
    async def lifespan(app):
        await run_in_threadpool(check_runtime, config.database_url)
        yield

    app = FastAPI(title="Smart CRM", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.settings = config

    @app.middleware("http")
    async def security(request, call_next):
        if request.method in MUTATIONS:
            provider_hook = request.method == "POST" and re.fullmatch(
                r"/api/webhooks/telegram/[0-9a-fA-F-]{36}", request.url.path
            )
            if not provider_hook and request.headers.get("origin") != config.origin:
                return JSONResponse({"detail": "Untrusted request origin"}, 403)
            length = request.headers.get("content-length")
            if request.method != "DELETE" and (length is None or not length.isdecimal()):
                return JSONResponse({"detail": "Content-Length required"}, 411)
            limit = (64 * 1024) if provider_hook else config.max_upload + 64 * 1024
            if length and (len(length) > 12 or int(length) > limit):
                return JSONResponse({"detail": "Request is too large"}, 413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        if config.secure_cookies:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    @app.exception_handler(RequestValidationError)
    def invalid(request, error):
        errors = [".".join(str(part) for part in item["loc"]) for item in error.errors()]
        return JSONResponse({"detail": "Invalid fields: " + ", ".join(errors)}, 422)

    @app.exception_handler(OperationalError)
    def unavailable(request, error):
        return JSONResponse({"detail": "Database temporarily unavailable"}, 503)

    @app.exception_handler(DataError)
    def invalid_data(request, error):
        return JSONResponse({"detail": "Input contains an unsupported character or value"}, 422)

    @app.get("/health")
    def health():
        try:
            check_runtime(config.database_url)
        except RuntimeError:
            return JSONResponse({"status": "unsafe_database_role"}, 503)
        return {"status": "ok"}

    @app.get("/", include_in_schema=False)
    @app.get("/chat/{workspace}", include_in_schema=False)
    def shell():
        return FileResponse(STATIC / "index.html")

    from . import account, ai, analytics, catalog, inbox, knowledge, privacy, records, team, telegram, workflows
    for module in (auth, account, catalog, inbox, knowledge, records, ai, team, workflows, privacy, telegram, analytics):
        app.include_router(module.router)
    app.mount("/assets", StaticFiles(directory=STATIC), name="assets")
    return app
