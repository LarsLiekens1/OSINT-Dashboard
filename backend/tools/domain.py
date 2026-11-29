# Domain recon: WHOIS (via RDAP, with classic WHOIS as fallback), DNS records
# and subdomains via certificate transparency (crt.sh).
import asyncio

import dns.asyncresolver
import dns.exception
import dns.resolver
from fastapi import APIRouter, HTTPException, Query

import history
import net
import validate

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


@router.get("/domain")
async def domain_recon(domain: str = Query(..., max_length=260)):
    # "www.example.com" -> "example.com": WHOIS and subdomains are about the main domain
    domain = validate.domain(domain).removeprefix("www.")
    # Run the three parts in parallel; each part has its own error message
    who, records, subs = await asyncio.gather(whois(domain), dns_records(domain), subdomains(domain))
    history.add("domain", domain, f"{subs.get('count', '?')} subdomains, {len(records.get('A', []))} A records")
    return {"domain": domain, "whois": who, "dns": records, "subdomains": subs}
