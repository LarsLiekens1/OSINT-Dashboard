# Input validation shared by several tools (domains, IPs).
import ipaddress
import re

from fastapi import HTTPException

# Valid hostname format: labels of max 63 characters, TLD of letters (or punycode)
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})$")


def domain(value: str) -> str:
    # Turn "https://www.Example.com/path" into plain "www.example.com"
    v = value.strip().lower()
    v = re.sub(r"^[a-z][a-z0-9+.-]*://", "", v).split("/")[0].split("?")[0].split(":")[0].rstrip(".")
    if v.startswith("*."):
        v = v[2:]
    try:
        v = v.encode("idna").decode()  # international domains (e.g. café.be) -> punycode
    except UnicodeError:
        raise HTTPException(400, "Invalid domain name.")
    if not DOMAIN_RE.fullmatch(v):
        raise HTTPException(400, "Invalid domain name, e.g. example.com.")
    return v


def ip(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    # Returns an IP object, or None if it isn't an IP
    try:
        return ipaddress.ip_address(value.strip())
    except ValueError:
        return None
