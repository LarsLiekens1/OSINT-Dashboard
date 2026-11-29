# IP lookup: geolocatie + ASN/ISP via een gratis API, en reverse DNS (PTR-record).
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
    # PTR-record: welke hostnaam hoort bij dit IP?
    try:
        answer = await dns.asyncresolver.resolve(dns.reversename.from_address(ip), "PTR", lifetime=5)
        return answer[0].to_text().rstrip(".")
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.Timeout):
        return None


async def resolve_host(host: str) -> str:
    # Hostnaam ingegeven? Zoek dan eerst het (eerste) A-record op
    try:
        answer = await dns.asyncresolver.resolve(host, "A", lifetime=5)
        return answer[0].to_text()
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.Timeout):
        raise HTTPException(404, f"Kon {host} niet omzetten naar een IP-adres.")


async def geolocate(ip: str) -> dict:
    if config.IPINFO_TOKEN:
        # Optioneel: ipinfo.io (HTTPS, vereist gratis token in .env)
        d = await net.get_json(f"https://ipinfo.io/{ip}/json", params={"token": config.IPINFO_TOKEN})
        lat, _, lon = (d.get("loc") or ",").partition(",")
        asn, _, org = (d.get("org") or "").partition(" ")
        return {"bron": "ipinfo.io", "land": d.get("country"), "regio": d.get("region"), "stad": d.get("city"),
                "postcode": d.get("postal"), "tijdzone": d.get("timezone"), "asn": asn, "isp": org,
                "lat": float(lat) if lat else None, "lon": float(lon) if lon else None}
    # Standaard: ip-api.com (gratis, geen key, max 45 requests/minuut, alleen http)
    d = await net.get_json(f"http://ip-api.com/json/{ip}", params={"fields": IP_API_FIELDS})
    if d.get("status") != "success":
        raise HTTPException(400, f"Geen geolocatie mogelijk: {d.get('message', 'onbekend')}.")
    return {"bron": "ip-api.com", "land": f"{d.get('country')} ({d.get('countryCode')})", "regio": d.get("regionName"),
            "stad": d.get("city"), "postcode": d.get("zip"), "tijdzone": d.get("timezone"), "asn": d.get("as"),
            "as-naam": d.get("asname"), "isp": d.get("isp"), "organisatie": d.get("org"),
            "mobiel netwerk": d.get("mobile"), "proxy/vpn": d.get("proxy"), "hosting/datacenter": d.get("hosting"),
            "lat": d.get("lat"), "lon": d.get("lon")}


@router.get("/ip")
async def ip_lookup(ip: str = Query(..., max_length=260)):
    query = ip.strip()
    addr = validate.ip(query)
    if addr is None:
        # Geen IP? Dan moet het een geldige hostnaam zijn
        try:
            host = validate.domain(query)
        except HTTPException:
            raise HTTPException(400, "Ongeldig IP-adres of hostnaam, bv. 8.8.8.8 of example.com.")
        addr = validate.ip(await resolve_host(host))

    result = {"ip": str(addr), "versie": f"IPv{addr.version}", "reverse_dns": await reverse_dns(str(addr))}
    if not addr.is_global:
        # Privé (192.168.x.x), loopback, ... hebben geen publieke locatie
        result["opmerking"] = "Privé of gereserveerd adres: geen geolocatie mogelijk."
        history.add("ip", query, "privé/gereserveerd adres")
        return result
    geo = result["geo"] = await geolocate(str(addr))
    history.add("ip", query, f"{geo.get('stad')}, {geo.get('land')} - {geo.get('isp')}")
    return result
