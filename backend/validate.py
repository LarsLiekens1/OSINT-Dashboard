# Inputvalidatie die door meerdere tools gebruikt wordt (domeinen, IP's).
import ipaddress
import re

from fastapi import HTTPException

# Geldig hostname-formaat: labels van max 63 tekens, TLD van letters (of punycode)
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})$")


def domain(value: str) -> str:
    # Maak van "https://www.Example.com/pad" gewoon "www.example.com"
    v = value.strip().lower()
    v = re.sub(r"^[a-z][a-z0-9+.-]*://", "", v).split("/")[0].split("?")[0].split(":")[0].rstrip(".")
    if v.startswith("*."):
        v = v[2:]
    try:
        v = v.encode("idna").decode()  # internationale domeinen (bv. café.be) -> punycode
    except UnicodeError:
        raise HTTPException(400, "Ongeldige domeinnaam.")
    if not DOMAIN_RE.fullmatch(v):
        raise HTTPException(400, "Ongeldige domeinnaam, bv. example.com.")
    return v


def ip(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    # Geeft een IP-object terug, of None als het geen IP is
    try:
        return ipaddress.ip_address(value.strip())
    except ValueError:
        return None
