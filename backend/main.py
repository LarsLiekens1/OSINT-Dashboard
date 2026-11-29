# FastAPI-app: hier worden alle tool-routers samengebracht onder /api.
import time
import traceback

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import config
import history
import terminal
from tools import domain, email_check, ip, metadata, password, phone, username, wayback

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
    try:
        response = await call_next(request)
    except Exception:
        # Onverwachte fout: kort in de terminal tonen, de gebruiker krijgt een nette melding
        terminal.log_request(request.method, request.url.path, 500, (time.perf_counter() - start) * 1000)
        print(terminal.red("  " + traceback.format_exc().strip().splitlines()[-1]))
        return JSONResponse({"detail": "Interne serverfout. Bekijk de backend-terminal voor details."}, 500)
    terminal.log_request(request.method, request.url.path, response.status_code, (time.perf_counter() - start) * 1000)
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Validatiefouten van FastAPI/Pydantic in begrijpelijk Nederlands
    err = exc.errors()[0]
    field = err["loc"][-1] if err.get("loc") else "invoer"
    messages = {
        "missing": "is verplicht",
        "string_too_short": "is te kort",
        "string_too_long": "is te lang",
        "int_parsing": "moet een getal zijn",
    }
    return JSONResponse({"detail": f"Ongeldige invoer: '{field}' {messages.get(err['type'], 'is ongeldig')}."}, 422)


# Elke tool is een module met een eigen router; alles komt onder /api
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
app.include_router(history.router, prefix="/api", tags=["history"])

# Namen van de geladen tools (voor de banner en /api/health)
TOOLS: list[str] = list(MODULES)


@app.get("/api/health")
def health():
    # Simpele check zodat de frontend weet of de backend draait
    return {"status": "ok", "version": app.version, "tools": TOOLS}
