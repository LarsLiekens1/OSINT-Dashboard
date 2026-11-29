# FastAPI app: all tool routers are combined here under /api.
import time
import traceback

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import config
import history
import terminal
from tools import (accounts, asn, breach, breach_demo, crypto, discord, domain, dorks, email_check, geo, github,
                   headers, ip, mac, metadata, password, pfp, phone, reverse_image, tls, unshorten, username, wayback)

app = FastAPI(title="OSINT Dashboard API", version="1.0.0")

# CORS: only the frontend(s) from the config may call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


import auth  # noqa: E402

app.middleware("http")(auth.middleware)  # optional password gate (off unless DASHBOARD_PASSWORD is set)
app.include_router(auth.router, prefix="/api", tags=["auth"])


@app.middleware("http")
async def log_requests(request: Request, call_next):
    # One clean log line per request instead of the default uvicorn log
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        # Unexpected error: show it briefly in the terminal, the user gets a clean message
        terminal.log_request(request.method, request.url.path, 500, (time.perf_counter() - start) * 1000)
        print(terminal.red("  " + traceback.format_exc().strip().splitlines()[-1]))
        return JSONResponse({"detail": "Internal server error. Check the backend terminal for details."}, 500)
    terminal.log_request(request.method, request.url.path, response.status_code, (time.perf_counter() - start) * 1000)
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # FastAPI/Pydantic validation errors as one short, readable sentence
    err = exc.errors()[0]
    field = err["loc"][-1] if err.get("loc") else "input"
    messages = {
        "missing": "is required",
        "string_too_short": "is too short",
        "string_too_long": "is too long",
        "int_parsing": "must be a number",
    }
    return JSONResponse({"detail": f"Invalid input: '{field}' {messages.get(err['type'], 'is invalid')}."}, 422)


# Every tool is a module with its own router; everything lives under /api
MODULES = {
    "username": username,
    "github": github,
    "metadata": metadata,
    "reverse-image": reverse_image,
    "pfp": pfp,
    "domain": domain,
    "ip": ip,
    "asn": asn,
    "email": email_check,
    "breach": breach,
    "breach-demo": breach_demo,
    "accounts": accounts,
    "discord": discord,
    "password": password,
    "phone": phone,
    "headers": headers,
    "tls": tls,
    "mac": mac,
    "unshorten": unshorten,
    "geo": geo,
    "wayback": wayback,
    "crypto": crypto,
    "dorks": dorks,
}
for name, module in MODULES.items():
    app.include_router(module.router, prefix="/api", tags=[name])
app.include_router(history.router, prefix="/api", tags=["history"])

from tools import board  # noqa: E402  (its own app-like router, not a single-endpoint tool)
app.include_router(board.router, prefix="/api", tags=["board"])

# Names of the loaded tools (for the banner and /api/health)
TOOLS: list[str] = list(MODULES)


@app.get("/api/health")
def health():
    # Simple check so the frontend knows whether the backend is running
    return {"status": "ok", "version": app.version, "tools": TOOLS}
