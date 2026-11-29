# ASN lookup: which networks (IP ranges) does an organisation own?
# An ASN (Autonomous System Number) is the "ID" of a network on the internet, e.g. AS13335 = Cloudflare.
# Source: RIPEstat Data API (free, no key), which aggregates routing data for the whole internet.
import asyncio
import ipaddress
import re
import time

from fastapi import APIRouter, HTTPException, Query

import history
import net
import validate

router = APIRouter()

RIPESTAT = "https://stat.ripe.net/data/{}/data.json"


# Routing data changes slowly: cache answers for an hour. A second lookup of the same
# network is instant (handy for live demos) and RIPEstat gets fewer requests.
CACHE_TTL = 3600
_cache: dict[tuple[str, str], tuple[float, dict]] = {}


async def ripestat(call: str, resource: str) -> dict:
    key = (call, resource.upper())
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL:
        return hit[1]
    # RIPEstat is sometimes slow for big networks: generous timeout
    d = await net.get_json(RIPESTAT.format(call), params={"resource": resource}, timeout=40)
    data = d.get("data") or {}
    _cache[key] = (time.monotonic(), data)
    return data


async def optional(call: str, resource: str) -> dict:
    # Extra details (neighbours, whois) may fail without breaking the whole lookup
    try:
        return await ripestat(call, resource)
    except HTTPException:
        return {}


async def resolve(query: str) -> tuple[str | None, list[dict]]:
    # Turn the input into an ASN number. Returns (asn, other candidates)
    q = query.strip()
    m = re.fullmatch(r"(?i)(?:AS)?(\d{1,10})", q)
    if m:
        return m[1], []
    if validate.ip(q):
        info = await ripestat("network-info", q)
        return (info.get("asns") or [None])[0], []
    # Otherwise: search by organisation name
    if not re.fullmatch(r"[\w .&-]{2,60}", q):
        raise HTTPException(400, "Enter an ASN (AS13335), an IP address or an organisation name.")
    data = await ripestat("searchcomplete", q)
    asns = next((c["suggestions"] for c in data.get("categories", []) if c.get("category") == "ASNs"), [])
    candidates = [{"asn": s["value"].removeprefix("AS"), "name": s.get("description") or s.get("label")} for s in asns[:15]]
    return (candidates[0]["asn"] if candidates else None), candidates[1:]


def whois_fields(data: dict) -> dict:
    # Flatten the RIPEstat whois records to a few interesting fields
    wanted = {"ASName": "as name", "OrgName": "organisation", "org-name": "organisation", "Country": "country",
              "country": "country", "RegDate": "registered", "created": "registered", "Updated": "updated"}
    out = {}
    for record in data.get("records", []):
        for item in record:
            label = wanted.get(item.get("key"))
            if label and label not in out:
                out[label] = item.get("value")
    return out


@router.get("/asn")
async def asn_lookup(query: str = Query(..., max_length=80)):
    asn, candidates = await resolve(query)
    if not asn:
        raise HTTPException(404, "No ASN found for this input.")

    overview, prefixes, neighbours, whois = await asyncio.gather(
        ripestat("as-overview", f"AS{asn}"),
        ripestat("announced-prefixes", f"AS{asn}"),
        optional("asn-neighbours", f"AS{asn}"),
        optional("whois", f"AS{asn}"),
    )

    if not overview.get("holder") and not prefixes.get("prefixes"):
        raise HTTPException(404, f"AS{asn} is not registered or has no data.")

    # Split the announced IP blocks in IPv4 and IPv6 and count the IPv4 addresses
    v4, v6 = [], []
    for p in prefixes.get("prefixes", []):
        try:
            net_ = ipaddress.ip_network(p["prefix"], strict=False)
        except ValueError:
            continue
        (v4 if net_.version == 4 else v6).append(net_)
    v4.sort(key=lambda n: (n.network_address, n.prefixlen))
    v6.sort(key=lambda n: (n.network_address, n.prefixlen))
    ipv4_total = sum(n.num_addresses for n in ipaddress.collapse_addresses(v4))

    # Neighbours: "left" = upstream (who they buy transit from), "right" = downstream (their customers)
    nb = neighbours.get("neighbours", [])
    known = bool(neighbours)  # False when RIPEstat didn't answer this part
    upstream = sorted((n for n in nb if n.get("type") == "left"), key=lambda n: -n.get("power", 0))

    history.add("asn", query, f"AS{asn} {overview.get('holder', '')} - {len(v4)} IPv4 / {len(v6)} IPv6 prefixes")
    return {
        "asn": f"AS{asn}",
        "holder": overview.get("holder"),
        "announced": overview.get("announced"),
        "registry": (overview.get("block") or {}).get("desc"),
        "whois": whois_fields(whois),
        "ipv4 prefixes": len(v4),
        "ipv6 prefixes": len(v6),
        "ipv4 addresses": ipv4_total,
        "upstream count": len(upstream) if known else None,
        "downstream count": sum(1 for n in nb if n.get("type") == "right") if known else None,
        "top upstream": [f"AS{n['asn']}" for n in upstream[:10]],
        "prefixes v4": [str(n) for n in v4[:500]],
        "prefixes v6": [str(n) for n in v6[:200]],
        "other matches": candidates,
    }
