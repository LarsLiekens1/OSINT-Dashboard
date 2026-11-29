# Username search (inspired by Sherlock and Maigret): check a username on hundreds of sites at once.
# Results are streamed live to the browser using Server-Sent Events (SSE).
import asyncio
import json
import re
import time
import unicodedata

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


def markers(value, username: str) -> list[str]:
    # A marker can be one string or a list; "{}" becomes the username; case-insensitive
    values = value if isinstance(value, list) else [value]
    return [v.replace("{}", username).lower() for v in values if v]


def detect(site: dict, r: httpx.Response, username: str) -> tuple[str, str]:
    # Decide the status: 'found', 'not_found' or 'error' (+ short explanation)
    code = r.status_code
    if code == 429:
        return "error", "rate limited (429)"
    if code in (401, 403, 503):
        return "error", f"blocked (HTTP {code})"

    check = site["check"]
    if check == "status":
        # Profile exists -> 2xx, otherwise usually 404
        if 200 <= code < 300:
            return "found", f"HTTP {code}"
        if code in (400, 404, 410) or code in site.get("not_found_codes", []):
            return "not_found", f"HTTP {code}"
        return "error", f"unexpected (HTTP {code})"

    if check == "message":
        # Detection based on text in the page/API response:
        # - "absent": text that only appears when the profile does NOT exist (error message)
        # - "present": text that only appears when the profile DOES exist
        body = r.text.lower()
        if code == 404 or any(m in body for m in markers(site.get("absent"), username)):
            return "not_found", "error text on page"
        present = markers(site.get("present"), username)
        if present and not any(m in body for m in present):
            return "not_found", "profile text missing"
        return "found", "profile text found" if present else "no error text"

    if check == "redirect":
        # Non-existing profiles are redirected to a recognisable URL
        if site["not_found_url"] in str(r.url) or code == 404:
            return "not_found", "redirected"
        return "found", "no redirect"

    if check == "no_redirect":
        # Requested WITHOUT following redirects: a profile answers directly (2xx),
        # a non-existing one redirects somewhere else (3xx) or gives 404
        if 200 <= code < 300:
            return "found", f"HTTP {code}"
        if 300 <= code < 400 or code in (404, 410):
            return "not_found", f"redirect (HTTP {code})" if code < 400 else f"HTTP {code}"
        return "error", f"unexpected (HTTP {code})"

    return "error", "unknown check"


async def check_site(client: httpx.AsyncClient, sem: asyncio.Semaphore, site: dict, username: str) -> dict:
    # replace() instead of format(): URLs may contain other braces
    url = site["url"].replace("{}", username)
    probe = site.get("probe", site["url"]).replace("{}", username)
    result = {"site": site["name"], "category": site.get("category", "other"), "url": url}

    # Some sites only allow certain usernames (e.g. no dots): then the profile can't exist
    if site.get("regex") and not re.search(site["regex"], username):
        result["status"], result["detail"] = "not_found", "name not allowed on this site"
        return result

    # The semaphore makes sure at most N requests run at the same time (no spamming)
    async with sem:
        try:
            # Sites with "browser": true block our honest User-Agent -> send browser headers.
            # Optional extra headers per site (e.g. a cookie to skip a consent page).
            headers = {**(BROWSER_HEADERS if site.get("browser") else {}), **site.get("headers", {})}
            follow = site["check"] != "no_redirect"
            r = await client.get(probe, headers=headers, follow_redirects=follow)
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


# Simple rate limit per client: max 5 searches per minute (one request per site per search)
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


def permutations(name: str) -> list[str]:
    # Turn a full name ("Jan Peeters") into the usernames people really use:
    # janpeeters, jan.peeters, jan_peeters, jpeeters, peetersj, peeters.jan, ...
    parts = re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode())
    if not parts:
        return []
    if len(parts) == 1:
        # Already a username: try the usual decorations
        p = parts[0]
        variants = [p, f"{p}_", f"_{p}", f"the{p}", f"real{p}", f"its{p}", f"{p}official", f"{p}1", f"{p}123"]
    else:
        # Everything after the first name is the last name: "Van den Broeck" -> "vandenbroeck"
        first, last, short = parts[0], "".join(parts[1:]), parts[-1]
        f, l_ = first[0], last[0]
        variants = [
            first + last, f"{first}.{last}", f"{first}_{last}", f"{first}-{last}",
            last + first, f"{last}.{first}", f"{last}_{first}",
            f + last, f"{f}.{last}", f"{f}_{last}", last + f,
            first + l_, f"{first}.{l_}",
            # Short last name without particles ("broeck") when the name has them
            *([first + short, f"{first}.{short}", f + short] if short != last else []),
            first, last, f"{first}{last}1", f"{first}{last}123", f"real{first}{last}", f"the{first}{last}",
        ]
    seen, out = set(), []
    for v in variants:
        if v and USERNAME_RE.fullmatch(v) and v not in seen:
            seen.add(v)
            out.append(v)
    return out


@router.get("/username/permutations")
def username_permutations(name: str = Query(..., min_length=1, max_length=80)):
    variants = permutations(name)
    if not variants:
        raise HTTPException(400, "Enter a name with letters or digits, e.g. Jan Peeters.")
    return {"name": name.strip(), "variants": variants}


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
