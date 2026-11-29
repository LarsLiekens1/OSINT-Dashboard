# Wayback lookup: oude snapshots van een URL via de CDX-API van de Wayback Machine (archive.org).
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
    # Alleen http(s)-URL's of kale domeinen; host wordt streng gevalideerd
    value = value.strip()
    if "://" not in value:
        value = "http://" + value
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(400, "Alleen http- en https-URL's zijn toegelaten.")
    host = validate.domain(parsed.hostname or "")
    return host + (parsed.path or "") + (f"?{parsed.query}" if parsed.query else "")


async def cdx(url: str, limit: int) -> list[dict]:
    # collapse=timestamp:8 -> maximaal één snapshot per dag; negatieve limit = de nieuwste N
    params = {"url": url, "output": "json", "fl": "timestamp,original,statuscode,mimetype",
              "collapse": "timestamp:8", "limit": str(limit)}
    rows = await net.get_json(CDX, params=params, timeout=30)
    snapshots = []
    for ts, original, status, mime in rows[1:]:  # eerste rij = kolomnamen
        snapshots.append({
            "datum": datetime.strptime(ts, "%Y%m%d%H%M%S").strftime("%Y-%m-%d %H:%M"),
            "status": status,
            "type": mime,
            "origineel": original,
            "archief": f"https://web.archive.org/web/{ts}/{original}",
        })
    return snapshots


@router.get("/wayback")
async def wayback(url: str = Query(..., max_length=2000)):
    target = normalize_url(url)
    # Oudste snapshot en de 100 nieuwste tegelijk ophalen
    first, latest = await asyncio.gather(cdx(target, 1), cdx(target, -100))
    history.add("wayback", target, f"eerste: {first[0]['datum']}, {len(latest)} recente" if first else "geen snapshots")
    return {
        "url": target,
        "eerste snapshot": first[0] if first else None,
        "aantal getoond": len(latest),
        "snapshots": list(reversed(latest)),  # nieuwste eerst
    }
