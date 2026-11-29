# Email check: formaat valideren, MX-records van het domein opvragen en wegwerpdomeinen herkennen.
# We sturen géén mail en praten niet met de mailserver: alleen DNS.
import re

import dns.asyncresolver
import dns.exception
import dns.resolver
from fastapi import APIRouter, HTTPException, Query

import config
import history
import validate

router = APIRouter()

# Praktische regex voor het deel vóór de @ (RFC 5322 "dot-atom", zonder exotische quotes)
LOCAL_RE = re.compile(r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*$")

DISPOSABLE = {
    line.strip().lower()
    for line in (config.BASE_DIR / "data" / "disposable_domains.txt").read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")
}
FREE_PROVIDERS = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "msn.com", "yahoo.com",
                  "icloud.com", "me.com", "proton.me", "protonmail.com", "gmx.com", "gmx.net", "aol.com",
                  "telenet.be", "skynet.be", "proximus.be", "hotmail.be", "live.be"}
ROLE_ACCOUNTS = {"admin", "info", "contact", "support", "sales", "noreply", "no-reply", "postmaster", "webmaster",
                 "abuse", "hello", "office", "billing", "security"}


def is_disposable(domain: str) -> bool:
    # Ook subdomeinen meetellen: x.mailinator.com is ook wegwerp
    parts = domain.split(".")
    return any(".".join(parts[i:]) in DISPOSABLE for i in range(len(parts) - 1))


async def mx_records(domain: str) -> tuple[list[str], str | None]:
    try:
        answer = await dns.asyncresolver.resolve(domain, "MX", lifetime=5)
        records = sorted((r.preference, r.exchange.to_text().rstrip(".")) for r in answer)
        # "0 ." = null MX (RFC 7505): dit domein ontvangt expliciet géén mail
        if records == [(0, "")]:
            return [], "Domein weigert expliciet e-mail (null MX)."
        return [f"{p} {host}" for p, host in records], None
    except dns.resolver.NXDOMAIN:
        return [], "Domein bestaat niet."
    except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        # Geen MX? Volgens de standaard valt mail dan terug op het A-record
        try:
            await dns.asyncresolver.resolve(domain, "A", lifetime=5)
            return [], "Geen MX-records, maar wel een A-record (mail kan daarheen gaan)."
        except dns.exception.DNSException:
            return [], "Geen MX- of A-records: dit domein kan geen mail ontvangen."
    except dns.exception.Timeout:
        return [], "DNS-timeout."


@router.get("/email")
async def email_check(email: str = Query(..., max_length=320)):
    email = email.strip()
    local, sep, domain_part = email.rpartition("@")
    # Formaatcontrole: precies één @, lengtes volgens RFC 5321, geldige tekens
    if not sep or not local or len(email) > 254 or len(local) > 64 or not LOCAL_RE.fullmatch(local):
        raise HTTPException(400, "Ongeldig e-mailformaat, bv. naam@example.com.")
    try:
        domain = validate.domain(domain_part)
    except HTTPException:
        raise HTTPException(400, "Ongeldig domein in het e-mailadres.")

    mx, note = await mx_records(domain)
    disposable = is_disposable(domain)
    can_receive = bool(mx) or (note or "").startswith("Geen MX-records, maar")

    if disposable:
        verdict = "Wegwerpadres: waarschijnlijk tijdelijk of anoniem."
    elif not can_receive:
        verdict = "Dit domein kan (waarschijnlijk) geen mail ontvangen."
    else:
        verdict = "Formaat en domein zien er geldig uit."
    history.add("email", f"{local}@{domain}", verdict)
    return {
        "email": f"{local}@{domain}",
        "formaat geldig": True,
        "domein": domain,
        "mx": mx,
        "mx opmerking": note,
        "kan mail ontvangen": can_receive,
        "wegwerpdomein": disposable,
        "gratis provider": domain in FREE_PROVIDERS,
        "rol-adres": local.lower() in ROLE_ACCOUNTS,
        "conclusie": verdict,
    }
