# IP lookup: geolocation + ASN/ISP via a free API, and reverse DNS (PTR record).
import dns.asyncresolver
import dns.exception
import dns.resolver
import dns.reversename
from fastapi import APIRouter, HTTPException, Query

import config
import history
import net
import validate

router = APIRouter()

IP_API_FIELDS = "status,message,country,countryCode,regionName,city,zip,lat,lon,timezone,isp,org,as,asname,mobile,proxy,hosting"


async def reverse_dns(ip: str) -> str | None:
    # PTR record: which hostname belongs to this IP?
    try:
        answer = await dns.asyncresolver.resolve(dns.reversename.from_address(ip), "PTR", lifetime=5)
        return answer[0].to_text().rstrip(".")
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.Timeout):
        return None


async def resolve_host(host: str) -> str:
    # Hostname given? Then look up its (first) A record first
    try:
        answer = await dns.asyncresolver.resolve(host, "A", lifetime=5)
        return answer[0].to_text()
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.Timeout):
        raise HTTPException(404, f"Could not resolve {host} to an IP address.")


async def geolocate(ip: str) -> dict:
    if config.IPINFO_TOKEN:
        # Optional: ipinfo.io (HTTPS, needs a free token in .env)
        d = await net.get_json(f"https://ipinfo.io/{ip}/json", params={"token": config.IPINFO_TOKEN})
        lat, _, lon = (d.get("loc") or ",").partition(",")
        asn, _, org = (d.get("org") or "").partition(" ")
        return {"source": "ipinfo.io", "country": d.get("country"), "region": d.get("region"), "city": d.get("city"),
                "postal code": d.get("postal"), "timezone": d.get("timezone"), "asn": asn, "isp": org,
                "lat": float(lat) if lat else None, "lon": float(lon) if lon else None}
    # Default: ip-api.com (free, no key, max 45 requests/minute, http only)
    d = await net.get_json(f"http://ip-api.com/json/{ip}", params={"fields": IP_API_FIELDS})
    if d.get("status") != "success":
        raise HTTPException(400, f"Geolocation not possible: {d.get('message', 'unknown')}.")
    return {"source": "ip-api.com", "country": f"{d.get('country')} ({d.get('countryCode')})", "region": d.get("regionName"),
            "city": d.get("city"), "postal code": d.get("zip"), "timezone": d.get("timezone"), "asn": d.get("as"),
            "as name": d.get("asname"), "isp": d.get("isp"), "organization": d.get("org"),
            "mobile network": d.get("mobile"), "proxy/vpn": d.get("proxy"), "hosting/datacenter": d.get("hosting"),
            "lat": d.get("lat"), "lon": d.get("lon")}


@router.get("/ip")
async def ip_lookup(ip: str = Query(..., max_length=260)):
    query = ip.strip()
    addr = validate.ip(query)
    if addr is None:
        # Not an IP? Then it must be a valid hostname
        try:
            host = validate.domain(query)
        except HTTPException:
            raise HTTPException(400, "Invalid IP address or hostname, e.g. 8.8.8.8 or example.com.")
        addr = validate.ip(await resolve_host(host))

    result = {"ip": str(addr), "version": f"IPv{addr.version}", "reverse_dns": await reverse_dns(str(addr))}
    if not addr.is_global:
        # Private (192.168.x.x), loopback, ... addresses have no public location
        result["note"] = "Private or reserved address: no geolocation possible."
        history.add("ip", query, "private/reserved address")
        return result
    geo = result["geo"] = await geolocate(str(addr))
    history.add("ip", query, f"{geo.get('city')}, {geo.get('country')} - {geo.get('isp')}")
    return result
