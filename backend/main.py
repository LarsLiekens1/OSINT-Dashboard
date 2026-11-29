# FastAPI-app: hier worden alle tool-routers samengebracht onder /api.
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

import config
import terminal

app = FastAPI(title="OSINT Dashboard API", version="1.0.0")

# CORS: alleen de frontend(s) uit de config mogen de API aanroepen
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    # Eén nette logregel per request in plaats van de standaard uvicorn-log
    start = time.perf_counter()
    response = await call_next(request)
    terminal.log_request(request.method, request.url.path, response.status_code, (time.perf_counter() - start) * 1000)
    return response


# Elke tool is een module met een eigen router; alles komt onder /api
from tools import domain, email_check, ip, metadata, password, phone, username, wayback  # noqa: E402

MODULES = {
    "username": username,
    "metadata": metadata,
    "domain": domain,
    "ip": ip,
    "email": email_check,
    "password": password,
    "phone": phone,
    "wayback": wayback,
}
for name, module in MODULES.items():
    app.include_router(module.router, prefix="/api", tags=[name])

# Namen van de geladen tools (voor de banner en /api/health)
TOOLS: list[str] = list(MODULES)


@app.get("/api/health")
def health():
    # Simpele check zodat de frontend weet of de backend draait
    return {"status": "ok", "version": app.version, "tools": TOOLS}
