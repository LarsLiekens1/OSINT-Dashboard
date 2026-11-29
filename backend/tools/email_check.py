# Email check: validate the format, look up the domain's MX records and detect disposable domains.
# We do NOT send any mail and never talk to the mail server: DNS only.
import re

import dns.asyncresolver
import dns.exception
import dns.resolver
from fastapi import APIRouter, HTTPException, Query

import config
import history
import validate

router = APIRouter()

# Practical regex for the part before the @ (RFC 5322 "dot-atom", without exotic quoting)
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
    # Subdomains count too: x.mailinator.com is also disposable
    parts = domain.split(".")
    return any(".".join(parts[i:]) in DISPOSABLE for i in range(len(parts) - 1))


async def mx_records(domain: str) -> tuple[list[str], str | None, bool]:
    # Returns (MX records, note, can the domain receive mail?)
    try:
        answer = await dns.asyncresolver.resolve(domain, "MX", lifetime=5)
        records = sorted((r.preference, r.exchange.to_text().rstrip(".")) for r in answer)
        # "0 ." = null MX (RFC 7505): this domain explicitly accepts NO mail
        if records == [(0, "")]:
            return [], "Domain explicitly refuses email (null MX).", False
        return [f"{p} {host}" for p, host in records], None, True
    except dns.resolver.NXDOMAIN:
        return [], "Domain does not exist.", False
    except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        # No MX? According to the standard, mail then falls back to the A record
        try:
            await dns.asyncresolver.resolve(domain, "A", lifetime=5)
            return [], "No MX records, but there is an A record (mail can go there).", True
        except dns.exception.DNSException:
            return [], "No MX or A records: this domain cannot receive mail.", False
    except dns.exception.Timeout:
        return [], "DNS timeout.", False


@router.get("/email")
async def email_check(email: str = Query(..., max_length=320)):
    email = email.strip()
    local, sep, domain_part = email.rpartition("@")
    # Format check: exactly one @, lengths per RFC 5321, valid characters
    if not sep or not local or len(email) > 254 or len(local) > 64 or not LOCAL_RE.fullmatch(local):
        raise HTTPException(400, "Invalid email format, e.g. name@example.com.")
    try:
        domain = validate.domain(domain_part)
    except HTTPException:
        raise HTTPException(400, "Invalid domain in the email address.")

    mx, note, can_receive = await mx_records(domain)
    disposable = is_disposable(domain)

    if disposable:
        verdict = "Disposable address: probably temporary or anonymous."
    elif not can_receive:
        verdict = "This domain (probably) cannot receive mail."
    else:
        verdict = "Format and domain look valid."
    history.add("email", f"{local}@{domain}", verdict)
    return {
        "email": f"{local}@{domain}",
        "valid format": True,
        "domain": domain,
        "mx": mx,
        "mx note": note,
        "can receive mail": can_receive,
        "disposable": disposable,
        "free provider": domain in FREE_PROVIDERS,
        "role address": local.lower() in ROLE_ACCOUNTS,
        "verdict": verdict,
    }
