# Username search (variant op Sherlock): check een gebruikersnaam op tientallen sites tegelijk.
# Resultaten worden live naar de browser gestuurd via Server-Sent Events (SSE).
import asyncio
import json
import re

import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

import config
import net

router = APIRouter()

# De sites staan in een JSON-bestand: url-patroon + hoe je een bestaand profiel herkent
SITES: list[dict] = json.loads((config.BASE_DIR / "data" / "sites.json").read_text(encoding="utf-8"))

# Alleen veilige tekens: voorkomt rare URL's en misbruik
USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,30}$")


def validate(username: str) -> str:
    username = username.strip()
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(400, "Ongeldige gebruikersnaam: 1-30 tekens, alleen letters, cijfers, punt, _ en -.")
    return username


def detect(site: dict, r: httpx.Response) -> tuple[str, str]:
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
        # Detectie op basis van tekst in de pagina/API-response
        body = r.text
        if "absent" in site:
            return ("not_found", "foutmelding op pagina") if site["absent"] in body or code == 404 else ("found", "geen foutmelding")
        return ("found", "profieltekst gevonden") if site["present"] in body else ("not_found", "profieltekst ontbreekt")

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
            r = await client.get(probe)
            result["status"], result["detail"] = detect(site, r)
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
    async with net.client() as client:
        tasks = [asyncio.create_task(check_site(client, sem, s, username)) for s in SITES]
        try:
            for next_done in asyncio.as_completed(tasks):
                yield sse({"type": "result", **(await next_done)})
        finally:
            # Sluit de gebruiker de pagina? Dan stoppen we de openstaande requests
            for t in tasks:
                t.cancel()
    yield sse({"type": "done"})


@router.get("/username/sites")
def list_sites():
    return {"count": len(SITES), "sites": [{"name": s["name"], "category": s.get("category")} for s in SITES]}


@router.get("/username/stream")
async def stream(username: str = Query(..., max_length=30)):
    username = validate(username)
    return StreamingResponse(
        search(username),
        media_type="text/event-stream",
        # Geen caching/buffering, anders komen de events niet live binnen
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
