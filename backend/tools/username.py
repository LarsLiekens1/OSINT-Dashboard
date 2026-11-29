# Username search (variant op Sherlock): check een gebruikersnaam op tientallen sites tegelijk.
# Resultaten worden live naar de browser gestuurd via Server-Sent Events (SSE).
import asyncio
import json
import re
import time

import httpx
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

import config
import history
import net

router = APIRouter()

# De sites staan in een JSON-bestand: url-patroon + hoe je een bestaand profiel herkent
SITES: list[dict] = json.loads((config.BASE_DIR / "data" / "sites.json").read_text(encoding="utf-8"))

# Headers van een gewone browser, alleen voor sites die een bot-User-Agent weigeren
BROWSER_HEADERS = {
    "User-Agent": config.BROWSER_USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Alleen veilige tekens: voorkomt rare URL's en misbruik
USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,30}$")


def validate(username: str) -> str:
    username = username.strip()
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(400, "Ongeldige gebruikersnaam: 1-30 tekens, alleen letters, cijfers, punt, _ en -.")
    return username


def detect(site: dict, r: httpx.Response, username: str) -> tuple[str, str]:
    # Bepaal de status: 'found', 'not_found' of 'error' (+ korte uitleg)
    code = r.status_code
    if code == 429:
        return "error", "rate limited (429)"
    if code in (401, 403, 503):
        return "error", f"geblokkeerd (HTTP {code})"

    check = site["check"]
    if check == "status":
        # Bestaat het profiel? Dan 200, anders meestal 404
        if code == 200:
            return "found", "HTTP 200"
        if code in (400, 404, 410):
            return "not_found", f"HTTP {code}"
        return "error", f"onverwacht (HTTP {code})"

    if check == "message":
        # Detectie op basis van tekst in de pagina/API-response.
        # "{}" in de zoektekst wordt de gebruikersnaam; hoofdletters maken niet uit.
        body = r.text.lower()
        if "absent" in site:
            marker = site["absent"].replace("{}", username).lower()
            return ("not_found", "foutmelding op pagina") if marker in body or code == 404 else ("found", "geen foutmelding")
        marker = site["present"].replace("{}", username).lower()
        return ("found", "profieltekst gevonden") if marker in body else ("not_found", "profieltekst ontbreekt")

    if check == "redirect":
        # Niet-bestaande profielen worden doorgestuurd naar een herkenbare URL
        if site["not_found_url"] in str(r.url) or code == 404:
            return "not_found", "doorgestuurd"
        return "found", "geen redirect"

    return "error", "onbekende check"


async def check_site(client: httpx.AsyncClient, sem: asyncio.Semaphore, site: dict, username: str) -> dict:
    url = site["url"].format(username)
    probe = site.get("probe", site["url"]).format(username)
    result = {"site": site["name"], "category": site.get("category", "other"), "url": url}
    # De semaphore zorgt dat er maximaal N requests tegelijk lopen (geen spam)
    async with sem:
        try:
            # Sites met "browser": true blokkeren onze eerlijke User-Agent -> stuur browser-headers.
            # Optionele extra headers per site (bv. een cookie om een toestemmingspagina over te slaan).
            headers = {**(BROWSER_HEADERS if site.get("browser") else {}), **site.get("headers", {})}
            r = await client.get(probe, headers=headers)
            result["status"], result["detail"] = detect(site, r, username)
        except httpx.TimeoutException:
            result["status"], result["detail"] = "error", "timeout"
        except httpx.RequestError:
            result["status"], result["detail"] = "error", "verbinding mislukt"
    return result


def sse(data: dict) -> str:
    # SSE-formaat: elke boodschap is "data: <json>" gevolgd door een lege regel
    return f"data: {json.dumps(data)}\n\n"


async def search(username: str):
    # Async generator: levert elk resultaat zodra het binnen is
    yield sse({"type": "start", "username": username, "total": len(SITES)})
    sem = asyncio.Semaphore(config.USERNAME_CONCURRENCY)
    found = 0
    async with net.client() as client:
        tasks = [asyncio.create_task(check_site(client, sem, s, username)) for s in SITES]
        try:
            for next_done in asyncio.as_completed(tasks):
                result = await next_done
                found += result["status"] == "found"
                yield sse({"type": "result", **result})
        finally:
            # Sluit de gebruiker de pagina? Dan stoppen we de openstaande requests
            for t in tasks:
                t.cancel()
    history.add("username", username, f"{found} van {len(SITES)} sites gevonden")
    yield sse({"type": "done", "found": found})


# Eenvoudige rate limit per client: max 5 zoekopdrachten per minuut (= max 500 requests naar sites)
RATE_LIMIT, RATE_WINDOW = 5, 60
_recent: dict[str, list[float]] = {}


def allowed(client_ip: str) -> bool:
    now = time.monotonic()
    hits = [t for t in _recent.get(client_ip, []) if now - t < RATE_WINDOW]
    if len(hits) >= RATE_LIMIT:
        _recent[client_ip] = hits
        return False
    _recent[client_ip] = hits + [now]
    return True


async def rate_limited():
    # Foutmelding als SSE-bericht, zodat de UI hem kan tonen (EventSource ziet geen HTTP-body)
    yield sse({"type": "error", "message": f"Rate limit: max {RATE_LIMIT} zoekopdrachten per minuut. Wacht even."})


@router.get("/username/sites")
def list_sites():
    return {"count": len(SITES), "sites": [{"name": s["name"], "category": s.get("category")} for s in SITES]}


@router.get("/username/stream")
async def stream(request: Request, username: str = Query(..., max_length=30)):
    username = validate(username)
    client_ip = request.client.host if request.client else "?"
    return StreamingResponse(
        search(username) if allowed(client_ip) else rate_limited(),
        media_type="text/event-stream",
        # Geen caching/buffering, anders komen de events niet live binnen
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
