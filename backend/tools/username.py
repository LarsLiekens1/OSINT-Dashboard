# Username search (inspired by Sherlock): check a username on 100+ sites at once.
# Results are streamed live to the browser using Server-Sent Events (SSE).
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

# Sites live in a JSON file: URL pattern + how to recognise an existing profile
SITES: list[dict] = json.loads((config.BASE_DIR / "data" / "sites.json").read_text(encoding="utf-8"))

# Regular browser headers, only for sites that reject a bot User-Agent
BROWSER_HEADERS = {
    "User-Agent": config.BROWSER_USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Safe characters only: prevents weird URLs and abuse
USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,30}$")


def validate(username: str) -> str:
    username = username.strip()
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(400, "Invalid username: 1-30 characters, only letters, digits, dot, _ and -.")
    return username


def detect(site: dict, r: httpx.Response, username: str) -> tuple[str, str]:
    # Decide the status: 'found', 'not_found' or 'error' (+ short explanation)
    code = r.status_code
    if code == 429:
        return "error", "rate limited (429)"
    if code in (401, 403, 503):
        return "error", f"blocked (HTTP {code})"

    check = site["check"]
    if check == "status":
        # Profile exists -> 200, otherwise usually 404
        if code == 200:
            return "found", "HTTP 200"
        if code in (400, 404, 410):
            return "not_found", f"HTTP {code}"
        return "error", f"unexpected (HTTP {code})"

    if check == "message":
        # Detection based on text in the page/API response.
        # "{}" in the marker becomes the username; matching is case-insensitive.
        body = r.text.lower()
        if "absent" in site:
            marker = site["absent"].replace("{}", username).lower()
            return ("not_found", "error text on page") if marker in body or code == 404 else ("found", "no error text")
        marker = site["present"].replace("{}", username).lower()
        return ("found", "profile text found") if marker in body else ("not_found", "profile text missing")

    if check == "redirect":
        # Non-existing profiles are redirected to a recognisable URL
        if site["not_found_url"] in str(r.url) or code == 404:
            return "not_found", "redirected"
        return "found", "no redirect"

    return "error", "unknown check"


async def check_site(client: httpx.AsyncClient, sem: asyncio.Semaphore, site: dict, username: str) -> dict:
    url = site["url"].format(username)
    probe = site.get("probe", site["url"]).format(username)
    result = {"site": site["name"], "category": site.get("category", "other"), "url": url}
    # The semaphore makes sure at most N requests run at the same time (no spamming)
    async with sem:
        try:
            # Sites with "browser": true block our honest User-Agent -> send browser headers.
            # Optional extra headers per site (e.g. a cookie to skip a consent page).
            headers = {**(BROWSER_HEADERS if site.get("browser") else {}), **site.get("headers", {})}
            r = await client.get(probe, headers=headers)
            result["status"], result["detail"] = detect(site, r, username)
        except httpx.TimeoutException:
            result["status"], result["detail"] = "error", "timeout"
        except httpx.RequestError:
            result["status"], result["detail"] = "error", "connection failed"
    return result


def sse(data: dict) -> str:
    # SSE format: every message is "data: <json>" followed by an empty line
    return f"data: {json.dumps(data)}\n\n"


async def search(username: str):
    # Async generator: yields each result as soon as it arrives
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
            # User closed the page? Then cancel the pending requests
            for t in tasks:
                t.cancel()
    history.add("username", username, f"found on {found} of {len(SITES)} sites")
    yield sse({"type": "done", "found": found})


# Simple rate limit per client: max 5 searches per minute (= max ~500 requests to sites)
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
    # Error sent as an SSE message so the UI can show it (EventSource can't read an HTTP body)
    yield sse({"type": "error", "message": f"Rate limit: max {RATE_LIMIT} searches per minute. Please wait a moment."})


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
        # No caching/buffering, otherwise events don't arrive live
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
