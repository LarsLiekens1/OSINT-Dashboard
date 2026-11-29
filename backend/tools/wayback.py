# Wayback lookup: old snapshots of a URL via the CDX API of the Wayback Machine (archive.org).
import asyncio
from datetime import datetime
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Query

import history
import net
import validate

router = APIRouter()

CDX = "https://web.archive.org/cdx/search/cdx"


def normalize_url(value: str) -> str:
    # Only http(s) URLs or bare domains; the host is strictly validated
    value = value.strip()
    if "://" not in value:
        value = "http://" + value
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(400, "Only http and https URLs are allowed.")
    host = validate.domain(parsed.hostname or "")
    return host + (parsed.path or "") + (f"?{parsed.query}" if parsed.query else "")


async def cdx(url: str, limit: int) -> list[dict]:
    # collapse=timestamp:8 -> at most one snapshot per day; negative limit = the newest N
    params = {"url": url, "output": "json", "fl": "timestamp,original,statuscode,mimetype",
              "collapse": "timestamp:8", "limit": str(limit)}
    rows = await net.get_json(CDX, params=params, timeout=30)
    snapshots = []
    for ts, original, status, mime in rows[1:]:  # first row = column names
        snapshots.append({
            "date": datetime.strptime(ts, "%Y%m%d%H%M%S").strftime("%Y-%m-%d %H:%M"),
            "status": status,
            "type": mime,
            "original": original,
            "archive": f"https://web.archive.org/web/{ts}/{original}",
        })
    return snapshots


@router.get("/wayback")
async def wayback(url: str = Query(..., max_length=2000)):
    target = normalize_url(url)
    # Fetch the oldest snapshot and the 100 newest at the same time
    first, latest = await asyncio.gather(cdx(target, 1), cdx(target, -100))
    history.add("wayback", target, f"first: {first[0]['date']}, {len(latest)} recent" if first else "no snapshots")
    return {
        "url": target,
        "first snapshot": first[0] if first else None,
        "shown": len(latest),
        "snapshots": list(reversed(latest)),  # newest first
    }
