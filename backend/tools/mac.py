# MAC address lookup: the first half of a MAC address (the OUI) identifies the manufacturer.
# Also reads the two special bits: locally-administered (randomised) and unicast/multicast.
import re

import httpx
from fastapi import APIRouter, HTTPException, Query

import config
import history

router = APIRouter()

HEX = re.compile(r"[0-9a-fA-F]{2}")


def normalize(value: str) -> list[str] | None:
    # Accept 44:38:39:ff:ef:57, 44-38-39-..., 443839ffef57, 4438.39ff.ef57
    parts = HEX.findall(value)
    return parts if len(parts) == 6 else None


@router.get("/mac")
async def mac_lookup(mac: str = Query(..., max_length=40)):
    parts = normalize(mac)
    if not parts:
        raise HTTPException(400, "Enter a MAC address, e.g. 44:38:39:FF:EF:57.")
    first = int(parts[0], 16)
    oui = ":".join(parts[:3]).upper()
    clean = ":".join(p.upper() for p in parts)

    vendor = None
    try:
        r = await httpx.AsyncClient(headers={"User-Agent": config.USER_AGENT}, timeout=10).get(f"https://api.macvendors.com/{clean}")
        if r.status_code == 200:
            vendor = r.text.strip()
    except httpx.HTTPError:
        vendor = None

    history.add("mac", clean, vendor or "unknown vendor")
    return {
        "mac": clean,
        "oui": oui,
        "vendor": vendor or "unknown (not in the public database)",
        "locally_administered": bool(first & 0b10),  # randomised / not a real factory address
        "multicast": bool(first & 0b01),             # multicast vs a single device (unicast)
        "note": "A locally-administered address is randomised (common on modern phones for Wi-Fi privacy) "
                "and does not reveal the real hardware vendor.",
    }
