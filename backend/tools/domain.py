# Domain recon: WHOIS (via RDAP, with classic WHOIS as fallback), DNS records,
# subdomains via certificate transparency (crt.sh) and a quick look at the website itself.
import asyncio
import base64
import hashlib
import html
import re
from urllib.parse import quote, urljoin

import dns.asyncresolver
import dns.exception
import dns.resolver
from fastapi import APIRouter, HTTPException, Query

import history
import net
import validate
from murmur import murmur3_32

router = APIRouter()

RECORD_TYPES = ["A", "AAAA", "MX", "TXT", "NS", "CNAME", "SOA"]


# ---------- WHOIS ----------

def vcard_name(entity: dict) -> str | None:
    # RDAP contacts use the jCard format: [["fn", {}, "text", "Name"], ...]
    for item in (entity.get("vcardArray") or [None, []])[1]:
        if item and item[0] == "fn":
            return item[3]
    return None


async def rdap(domain: str) -> dict:
    # RDAP is the modern, structured (JSON) successor of WHOIS
    r = await net.get(f"https://rdap.org/domain/{domain}", timeout=15)
    if r.status_code != 200:
        raise LookupError(f"RDAP returned HTTP {r.status_code}")
    data = r.json()
    events = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])}
    registrar = next((vcard_name(e) for e in data.get("entities", []) if "registrar" in e.get("roles", [])), None)
    return {
        "source": "RDAP",
        "domain": data.get("ldhName", domain).lower(),
        "registrar": registrar,
        "registered": events.get("registration"),
        "expires": events.get("expiration"),
        "last changed": events.get("last changed"),
        "status": data.get("status"),
        "nameservers": [ns.get("ldhName", "").lower() for ns in data.get("nameservers", [])],
        "dnssec": (data.get("secureDNS") or {}).get("delegationSigned"),
    }


async def whois_query(server: str, query: str) -> str:
    # Classic WHOIS: plain text over TCP port 43 (no shell command -> no command injection)
    reader, writer = await asyncio.wait_for(asyncio.open_connection(server, 43), 10)
    try:
        writer.write(f"{query}\r\n".encode())
        await writer.drain()
        data = await asyncio.wait_for(reader.read(-1), 10)  # read until the server closes the connection
    finally:
        writer.close()
    return data.decode("utf-8", "ignore")


async def whois(domain: str) -> dict:
    try:
        return await rdap(domain)
    except (LookupError, HTTPException, ValueError):
        pass
    # Fallback: IANA tells us which WHOIS server belongs to the TLD
    try:
        iana = await whois_query("whois.iana.org", domain.rsplit(".", 1)[-1])
        server = next((line.split(":", 1)[1].strip() for line in iana.splitlines() if line.lower().startswith("whois:")), None)
        if not server:
            return {"error": "No WHOIS server found for this TLD."}
        raw = await whois_query(server, domain)
        return {"source": f"WHOIS ({server})", "raw": raw.strip()[:6000]}
    except (OSError, asyncio.TimeoutError):
        return {"error": "WHOIS server unreachable (timeout)."}


# ---------- DNS ----------

async def dns_records(domain: str) -> dict:
    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = 5  # max 5 seconds per query

    async def one(rtype: str):
        try:
            answer = await resolver.resolve(domain, rtype)
            return rtype, sorted(r.to_text().strip('"') for r in answer)
        except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
            return rtype, []
        except dns.resolver.NXDOMAIN:
            return rtype, None  # domain does not exist
        except dns.exception.Timeout:
            return rtype, ["(timeout)"]

    results = dict(await asyncio.gather(*(one(t) for t in RECORD_TYPES)))
    if all(v is None for v in results.values()):
        return {"error": "Domain does not exist (NXDOMAIN)."}
    return {k: v or [] for k, v in results.items()}


# ---------- subdomains ----------

async def subdomains(domain: str) -> dict:
    # Every publicly trusted TLS certificate is logged (certificate transparency);
    # crt.sh searches those logs. '%' is the wildcard -> all *.domain
    # crt.sh is often overloaded: retry once on a server error
    for attempt in range(2):
        try:
            r = await net.get("https://crt.sh/", params={"q": f"%.{domain}", "output": "json"}, timeout=45)
        except HTTPException as e:
            return {"error": f"crt.sh: {e.detail}"}
        if r.status_code < 500:
            break
        await asyncio.sleep(2)
    if r.status_code != 200:
        return {"error": f"crt.sh is overloaded (HTTP {r.status_code}). Try again later."}
    try:
        rows = r.json()
    except ValueError:
        return {"error": "crt.sh returned an invalid response."}
    names = set()
    for row in rows:
        for name in row.get("name_value", "").lower().split("\n"):
            name = name.strip().removeprefix("*.")
            if name.endswith("." + domain) or name == domain:
                names.add(name)
    found = sorted(names)
    return {"count": len(found), "subdomains": found[:1000], "certificates": len(rows)}


# ---------- website ----------

# Security headers a modern website should send, with a short explanation
SECURITY_HEADERS = {
    "strict-transport-security": "HSTS: browsers must always use HTTPS",
    "content-security-policy": "CSP: limits where scripts may come from (XSS protection)",
    "x-frame-options": "blocks clickjacking (page inside a hidden frame)",
    "x-content-type-options": "stops the browser from guessing file types",
    "referrer-policy": "limits what the Referer header leaks",
    "permissions-policy": "limits browser features such as camera and microphone",
}


async def fetch_text(url: str) -> str | None:
    # Small text files such as robots.txt; HTML pages (soft 404s) are ignored
    try:
        r = await net.get(url, timeout=8)
    except HTTPException:
        return None
    if r.status_code != 200 or "html" in r.headers.get("content-type", ""):
        return None
    return r.text.strip()[:3000] or None


async def favicon(page: str, final_url: str) -> dict | None:
    # Find the favicon (<link rel="icon" href="..."> or /favicon.ico) and compute Shodan's hash:
    # murmur3 of the base64-encoded icon. Same hash = same website software/brand on another server,
    # which can reveal forgotten test servers or the real server behind a CDN.
    href = None
    for tag in re.finditer(r"<link\b[^>]*>", page, re.I):
        rel = re.search(r"rel=[\"']([^\"']+)", tag[0], re.I)
        # Only rel="icon" / "shortcut icon", not "apple-touch-icon", "mask-icon", "fluid-icon"...
        if rel and "icon" in rel[1].lower().split():
            href = re.search(r"href=[\"']([^\"']+)", tag[0], re.I)
            if href:
                break
    url = urljoin(final_url, href[1] if href else "/favicon.ico")
    if not url.startswith(("http://", "https://")):
        return None  # e.g. an inline data: URL
    try:
        r = await net.get(url, timeout=8)
    except HTTPException:
        return None
    if r.status_code != 200 or not r.content or len(r.content) > 500_000 or "html" in r.headers.get("content-type", ""):
        return None
    h = murmur3_32(base64.encodebytes(r.content))
    fofa_query = base64.b64encode(f'icon_hash="{h}"'.encode()).decode()
    return {
        "url": url,
        "size": len(r.content),
        "hash": h,
        "md5": hashlib.md5(r.content).hexdigest(),
        "shodan": f"https://www.shodan.io/search?query=http.favicon.hash%3A{h}",
        "fofa": f"https://en.fofa.info/result?qbase64={quote(fofa_query)}",
    }


async def website(domain: str) -> dict:
    # Visit the homepage once (HTTPS first, then HTTP) and look at what it reveals
    try:
        r = await net.get(f"https://{domain}", timeout=10)
    except HTTPException:
        try:
            r = await net.get(f"http://{domain}", timeout=10)
        except HTTPException as e:
            return {"error": e.detail}
    h = r.headers
    page = r.text[:300_000]
    title = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
    generator = re.search(r"<meta[^>]+name=[\"']generator[\"'][^>]+content=[\"']([^\"']+)", page, re.I)
    base = f"{r.url.scheme}://{r.url.host}"
    robots, security_txt, icon = await asyncio.gather(
        fetch_text(f"{base}/robots.txt"), fetch_text(f"{base}/.well-known/security.txt"), favicon(page, str(r.url)),
    )
    present = {name: h[name][:300] for name in SECURITY_HEADERS if name in h}
    return {
        "final url": str(r.url),
        "status": r.status_code,
        "https": r.url.scheme == "https",
        "title": html.unescape(" ".join(title.group(1).split()))[:200] if title else None,
        "server": h.get("server"),
        "powered by": h.get("x-powered-by"),
        "generator": generator.group(1)[:100] if generator else None,
        "security headers": {
            "score": f"{len(present)}/{len(SECURITY_HEADERS)}",
            "present": present,
            "missing": {name: why for name, why in SECURITY_HEADERS.items() if name not in present},
        },
        "robots.txt": robots,
        "security.txt": security_txt,
        "favicon": icon,
    }


# ---------- breaches of the domain itself ----------

async def domain_breaches(domain: str) -> dict:
    # Was this website/company itself ever breached? (XposedOrNot, free, no key)
    try:
        d = await net.get_json("https://api.xposedornot.com/v1/breaches", params={"domain": domain}, timeout=15)
    except HTTPException as e:
        return {"error": e.detail}
    items = d.get("exposedBreaches") or []
    return {
        "count": len(items),
        "breaches": [{
            "name": b.get("breachID"),
            "date": (b.get("breachedDate") or "")[:10],
            "records": b.get("exposedRecords"),
            "exposed data": b.get("exposedData") or [],
            "password storage": b.get("passwordRisk"),
            "verified": b.get("verified"),
            "description": (b.get("exposureDescription") or "")[:500],
        } for b in items],
    }


@router.get("/domain")
async def domain_recon(domain: str = Query(..., max_length=260)):
    # "www.example.com" -> "example.com": WHOIS and subdomains are about the main domain
    domain = validate.domain(domain).removeprefix("www.")
    # Run the three parts in parallel; each part has its own error message
    who, records, subs, web, leaks = await asyncio.gather(
        whois(domain), dns_records(domain), subdomains(domain), website(domain), domain_breaches(domain),
    )
    history.add("domain", domain, f"{subs.get('count', '?')} subdomains, {len(records.get('A', []))} A records"
                + (f", {leaks['count']} breaches" if leaks.get("count") else ""))
    return {"domain": domain, "whois": who, "dns": records, "subdomains": subs, "web": web, "breaches": leaks}
