# IP lookup: geolocation + ASN/ISP via a free API, reverse DNS (PTR record),
# and open ports / known vulnerabilities from Shodan InternetDB.
import asyncio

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


# Well-known ports -> service name; "risky" ones should normally never be open to the internet
PORTS = {
    21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS", 80: "HTTP", 110: "POP3", 123: "NTP", 143: "IMAP", 161: "SNMP",
    389: "LDAP", 443: "HTTPS", 445: "SMB", 465: "SMTPS", 500: "IPsec/IKE", 587: "SMTP submission", 993: "IMAPS",
    995: "POP3S", 1433: "MS SQL", 1701: "L2TP", 1723: "PPTP VPN", 1883: "MQTT", 2082: "cPanel", 2083: "cPanel (SSL)",
    2086: "WHM", 2087: "WHM (SSL)", 2095: "Webmail", 2096: "Webmail (SSL)", 3306: "MySQL", 3389: "RDP (Remote Desktop)",
    5060: "SIP (VoIP)", 5432: "PostgreSQL", 5900: "VNC", 6379: "Redis", 8080: "HTTP (alt)", 8443: "HTTPS (alt)",
    8880: "HTTP (alt)", 9200: "Elasticsearch", 11211: "Memcached", 27017: "MongoDB",
}
RISKY = {21, 23, 445, 1433, 3306, 3389, 5432, 5900, 6379, 9200, 11211, 27017}


async def open_ports(ip: str) -> dict:
    # Shodan InternetDB: free, no key. Shodan scans the whole internet continuously;
    # we only READ its results, we never scan anything ourselves.
    try:
        r = await net.get(f"https://internetdb.shodan.io/{ip}", timeout=10)
    except HTTPException as e:
        return {"error": e.detail}
    if r.status_code == 404:
        return {"ports": [], "vulns": [], "hostnames": [], "cpes": [], "tags": [], "note": "Shodan has no data for this IP."}
    if r.status_code != 200:
        return {"error": f"InternetDB returned HTTP {r.status_code}."}
    d = r.json()
    ports = [{"port": p, "service": PORTS.get(p, "unknown"), "risky": p in RISKY} for p in sorted(d.get("ports", []))]
    return {
        "ports": ports,
        "vulns": sorted(d.get("vulns", [])),  # known CVEs for the detected software versions
        "hostnames": d.get("hostnames", [])[:50],
        "cpes": d.get("cpes", []),  # detected software (CPE = standard software identifier)
        "tags": d.get("tags", []),
    }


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
    # Geolocation and open ports in parallel
    geo, ports = await asyncio.gather(geolocate(str(addr)), open_ports(str(addr)))
    result["geo"], result["shodan"] = geo, ports
    summary = f"{geo.get('city')}, {geo.get('country')} - {geo.get('isp')}"
    if ports.get("ports"):
        summary += f" - {len(ports['ports'])} open ports"
    history.add("ip", query, summary)
    return result
