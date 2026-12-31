"""Entry point — FastAPI app + dashboard static files + uvicorn runner.

Chalane ke liye:
    python -m app.webui          # ya
    uvicorn app.webui:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import audit
from .config import APP_NAME, APP_TAGLINE, VERSION, settings
from .server import api

STATIC_DIR = Path(__file__).resolve().parent / "static"

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("ratansec")


@asynccontextmanager
async def lifespan(app: FastAPI):
    audit.log(
        "boot",
        version=VERSION,
        auth=settings.secure,
        ai=settings.ai_configured,
        model=settings.model,
        scope=settings.allowed_targets or ["(unset → manual approval)"],
        approval_mode=settings.effective_approval_mode,
    )
    if not settings.secure:
        log.warning("APP_PASSWORD set nahi hai — dashboard bina auth ke khula hai. Public deploy se pehle password lagao!")
    if not settings.ai_configured:
        log.warning("AI disabled hai — FREE_AI_FALLBACK=1 rakho ya API key set karo (tools kaam karenge).")
    elif settings.free_mode:
        log.info("Free Auto AI active (Pollinations, no key required — ~1 req/45s). Fast/private quota ke liye GROQ_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY set karo.")
    log.info("%s %s ready | approval_mode=%s", APP_NAME, VERSION, settings.effective_approval_mode)
    yield
    audit.log("shutdown", version=VERSION)


app = FastAPI(
    title=APP_NAME,
    description=APP_TAGLINE,
    version=VERSION,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
    lifespan=lifespan,
)

def _allowed_origins() -> list[str]:
    raw = os.environ.get("ALLOWED_ORIGINS", "").strip()
    if raw:
        return [o.strip() for o in raw.split(",") if o.strip() and o.strip() != "*"]
    port = os.environ.get("PORT", "8000").strip() or "8000"
    origins = [
        f"http://127.0.0.1:{port}",
        f"http://localhost:{port}",
        f"http://[::1]:{port}",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://[::1]:8000",
    ]
    return list(dict.fromkeys(origins))


app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Agent-Token"],
)

app.include_router(api)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'",
    )
    return response


@app.exception_handler(Exception)
async def unhandled(request, exc):  # pragma: no cover - defensive
    log.exception("Unhandled error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def run() -> None:  # pragma: no cover
    import uvicorn

    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    trust_proxy = os.environ.get("TRUST_PROXY", "").strip().lower() in ("1", "true", "yes", "on")
    kwargs = {"host": host, "port": port, "log_level": settings.log_level, "proxy_headers": trust_proxy}
    if trust_proxy:
        kwargs["forwarded_allow_ips"] = os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1")
    uvicorn.run("app.webui:app", **kwargs)


if __name__ == "__main__":  # pragma: no cover
    run()
