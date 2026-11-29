# URL unshortener: expand shortened links (bit.ly, t.co, ...) by following the redirect chain
# step by step, WITHOUT loading the final page's content. Shows every hop and the destination.
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, HTTPException, Query

import config
import history

router = APIRouter()

MAX_HOPS = 15


@router.get("/unshorten")
async def unshorten(url: str = Query(..., max_length=2000)):
    url = url.strip()
    if "://" not in url:
        url = "http://" + url
    if urlparse(url).scheme not in ("http", "https"):
        raise HTTPException(400, "Only http and https URLs are allowed.")

    chain = []
    async with httpx.AsyncClient(headers={"User-Agent": config.USER_AGENT}, timeout=10, follow_redirects=False) as client:
        current = url
        for _ in range(MAX_HOPS):
            host = urlparse(current).netloc
            try:
                r = await client.get(current)
            except httpx.TimeoutException:
                chain.append({"url": current, "status": "timeout", "host": host})
                break
            except httpx.RequestError:
                chain.append({"url": current, "status": "unreachable", "host": host})
                break
            location = r.headers.get("location")
            chain.append({"url": current, "status": r.status_code, "host": host, "server": r.headers.get("server")})
            if not (300 <= r.status_code < 400 and location):
                break
            # Resolve relative redirects against the current URL
            current = str(httpx.URL(current).join(location))
            if urlparse(current).scheme not in ("http", "https"):
                chain.append({"url": current, "status": "blocked (non-http scheme)", "host": urlparse(current).netloc})
                break
        else:
            chain.append({"url": current, "status": "stopped (too many redirects)", "host": urlparse(current).netloc})

    final = chain[-1]
    history.add("unshorten", url[:200], f"{len(chain)} hops -> {final.get('host')}")
    return {
        "input": url,
        "hops": len(chain) - 1,
        "final_url": final["url"],
        "final_host": final.get("host"),
        "chain": chain,
        "note": "Only redirects were followed; the destination page itself was not loaded.",
    }
