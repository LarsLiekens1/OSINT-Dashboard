# Domain recon: WHOIS (via RDAP, met klassieke WHOIS als fallback), DNS-records
# en subdomeinen via certificate transparency (crt.sh).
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
    # RDAP-contacten staan in jCard-formaat: [["fn", {}, "text", "Naam"], ...]
    for item in (entity.get("vcardArray") or [None, []])[1]:
        if item and item[0] == "fn":
            return item[3]
    return None


async def rdap(domain: str) -> dict:
    # RDAP is de moderne, gestructureerde (JSON) opvolger van WHOIS
    r = await net.get(f"https://rdap.org/domain/{domain}", timeout=15)
    if r.status_code != 200:
        raise LookupError(f"RDAP gaf HTTP {r.status_code}")
    data = r.json()
    events = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])}
    registrar = next((vcard_name(e) for e in data.get("entities", []) if "registrar" in e.get("roles", [])), None)
    return {
        "bron": "RDAP",
        "domein": data.get("ldhName", domain).lower(),
        "registrar": registrar,
        "geregistreerd": events.get("registration"),
        "vervalt": events.get("expiration"),
        "laatst gewijzigd": events.get("last changed"),
        "status": data.get("status"),
        "nameservers": [ns.get("ldhName", "").lower() for ns in data.get("nameservers", [])],
        "dnssec": (data.get("secureDNS") or {}).get("delegationSigned"),
    }


async def whois_query(server: str, query: str) -> str:
    # Klassieke WHOIS: tekst over TCP-poort 43 (geen shell-commando -> geen command injection)
    reader, writer = await asyncio.wait_for(asyncio.open_connection(server, 43), 10)
    try:
        writer.write(f"{query}\r\n".encode())
        await writer.drain()
        data = await asyncio.wait_for(reader.read(-1), 10)  # lezen tot de server de verbinding sluit
    finally:
        writer.close()
    return data.decode("utf-8", "ignore")


async def whois(domain: str) -> dict:
    try:
        return await rdap(domain)
    except (LookupError, HTTPException, ValueError):
        pass
    # Fallback: IANA vertelt welke WHOIS-server bij de TLD hoort
    try:
        iana = await whois_query("whois.iana.org", domain.rsplit(".", 1)[-1])
        server = next((line.split(":", 1)[1].strip() for line in iana.splitlines() if line.lower().startswith("whois:")), None)
        if not server:
            return {"error": "Geen WHOIS-server gevonden voor deze TLD."}
        raw = await whois_query(server, domain)
        return {"bron": f"WHOIS ({server})", "raw": raw.strip()[:6000]}
    except (OSError, asyncio.TimeoutError):
        return {"error": "WHOIS-server niet bereikbaar (timeout)."}


# ---------- DNS ----------

async def dns_records(domain: str) -> dict:
    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = 5  # max 5 seconden per query

    async def one(rtype: str):
        try:
            answer = await resolver.resolve(domain, rtype)
            return rtype, sorted(r.to_text().strip('"') for r in answer)
        except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
            return rtype, []
        except dns.resolver.NXDOMAIN:
            return rtype, None  # domein bestaat niet
        except dns.exception.Timeout:
            return rtype, ["(timeout)"]

    results = dict(await asyncio.gather(*(one(t) for t in RECORD_TYPES)))
    if all(v is None for v in results.values()):
        return {"error": "Domein bestaat niet (NXDOMAIN)."}
    return {k: v or [] for k, v in results.items()}


# ---------- subdomeinen ----------

async def subdomains(domain: str) -> dict:
    # Elke publiek vertrouwd TLS-certificaat wordt gelogd (certificate transparency);
    # crt.sh doorzoekt die logs. '%' is de wildcard -> alle *.domain
    # crt.sh is vaak overbelast: bij een serverfout nog één keer proberen
    for attempt in range(2):
        try:
            r = await net.get("https://crt.sh/", params={"q": f"%.{domain}", "output": "json"}, timeout=45)
        except HTTPException as e:
            return {"error": f"crt.sh: {e.detail}"}
        if r.status_code < 500:
            break
        await asyncio.sleep(2)
    if r.status_code != 200:
        return {"error": f"crt.sh is overbelast (HTTP {r.status_code}). Probeer later opnieuw."}
    try:
        rows = r.json()
    except ValueError:
        return {"error": "crt.sh gaf een ongeldig antwoord."}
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
    # "www.example.com" -> "example.com": WHOIS en subdomeinen gaan over het hoofddomein
    domain = validate.domain(domain).removeprefix("www.")
    # De drie onderdelen tegelijk uitvoeren; elk onderdeel heeft zijn eigen foutmelding
    who, records, subs = await asyncio.gather(whois(domain), dns_records(domain), subdomains(domain))
    history.add("domain", domain, f"{subs.get('count', '?')} subdomeinen, {len(records.get('A', []))} A-records")
    return {"domain": domain, "whois": who, "dns": records, "subdomains": subs}
