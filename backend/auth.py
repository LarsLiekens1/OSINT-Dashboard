# Optional password lock for the whole dashboard. It is OFF by default and only switches on when
# DASHBOARD_PASSWORD is set in .env. Meant for when you expose the dashboard on a home server:
# it is a simple shared-password gate, not a full user system.
import secrets

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import config

router = APIRouter()

COOKIE = "osint_session"
_tokens: set[str] = set()  # valid session tokens (reset when the backend restarts)

# These paths work without logging in (health check, and the auth endpoints themselves)
OPEN_PATHS = {"/api/health", "/api/auth", "/api/login", "/api/logout"}


def enabled() -> bool:
    return bool(config.DASHBOARD_PASSWORD)


def authed(request: Request) -> bool:
    return request.cookies.get(COOKIE, "") in _tokens


async def middleware(request: Request, call_next):
    # Block API calls that need a login; everything else passes through
    if enabled() and request.url.path.startswith("/api/") and request.url.path not in OPEN_PATHS \
            and request.method != "OPTIONS" and not authed(request):
        return JSONResponse({"detail": "Login required."}, status_code=401)
    return await call_next(request)


class LoginIn(BaseModel):
    password: str


@router.get("/auth")
def auth_status(request: Request):
    return {"required": enabled(), "authenticated": not enabled() or authed(request)}


@router.post("/login")
def login(body: LoginIn, response: Response):
    if not enabled():
        return {"ok": True, "required": False}
    # constant-time comparison so timing doesn't leak the password
    if not secrets.compare_digest(body.password, config.DASHBOARD_PASSWORD):
        return JSONResponse({"detail": "Wrong password."}, status_code=401)
    token = secrets.token_urlsafe(32)
    _tokens.add(token)
    response.set_cookie(COOKIE, token, httponly=True, samesite="lax", max_age=7 * 24 * 3600)
    return {"ok": True}


@router.post("/logout")
def logout(request: Request, response: Response):
    _tokens.discard(request.cookies.get(COOKIE, ""))
    response.delete_cookie(COOKIE)
    return {"ok": True}
