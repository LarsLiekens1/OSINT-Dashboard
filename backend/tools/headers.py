# Email header analyzer: paste the raw headers of an email and see the delivery path,
# the originating IP, and whether SPF/DKIM/DMARC passed. Everything is parsed offline.
import re
from email import message_from_string
from email.utils import parseaddr, parsedate_to_datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import history

router = APIRouter()

# Strict IPv4 (each octet 0-255), so timestamps like "09:15:02" are never mistaken for an IP
IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")
# IPv6 only when it actually contains "::"
IPV6_RE = re.compile(r"\b[0-9a-fA-F:]*::[0-9a-fA-F:]+\b")
PRIVATE = ("10.", "192.168.", "127.", "172.16.", "172.17.", "172.18.", "172.19.", "172.2", "172.30.", "172.31.", "::1", "fe80")


def find_ip(line: str) -> str | None:
    v4 = IPV4_RE.findall(line)
    public = next((ip for ip in v4 if not ip.startswith(PRIVATE)), v4[0] if v4 else None)
    if public:
        return public
    m = IPV6_RE.search(line)
    return m.group(0) if m else None


class HeaderIn(BaseModel):
    raw: str = Field(..., min_length=10, max_length=100_000)


def auth_result(headers: list[str], mechanism: str) -> str | None:
    # Read spf=/dkim=/dmarc= from Authentication-Results or Received-SPF
    for h in headers:
        m = re.search(rf"\b{mechanism}=(\w+)", h, re.I)
        if m:
            return m.group(1).lower()
    return None


def parse_received(line: str) -> dict:
    # One hop: "from X by Y ... ; <date>"
    line = " ".join(line.split())
    frm = re.search(r"\bfrom\s+(\S+)", line, re.I)
    by = re.search(r"\bby\s+(\S+)", line, re.I)
    public = find_ip(line)
    date = None
    if ";" in line:
        try:
            date = parsedate_to_datetime(line.rsplit(";", 1)[1].strip()).strftime("%Y-%m-%d %H:%M:%S %z")
        except (ValueError, TypeError, IndexError):
            date = None
    return {"from": frm.group(1) if frm else None, "by": by.group(1) if by else None, "ip": public, "date": date}


@router.post("/headers")
def analyze(body: HeaderIn):
    try:
        msg = message_from_string(body.raw)
    except Exception:
        raise HTTPException(400, "Could not parse these headers.")
    if not msg.items():
        raise HTTPException(400, "No headers found. Paste the full raw email header block.")

    from_name, from_addr = parseaddr(msg.get("From", ""))
    _, return_path = parseaddr(msg.get("Return-Path", ""))
    _, reply_to = parseaddr(msg.get("Reply-To", ""))
    from_domain = from_addr.split("@")[-1].lower() if "@" in from_addr else None

    # Received hops: the email lists them newest-first, so reverse for the real travel order
    received = [parse_received(v) for v in msg.get_all("Received", [])]
    hops = list(reversed(received))
    origin = next((h for h in hops if h["ip"]), None)

    auth = msg.get_all("Authentication-Results", []) + msg.get_all("Received-SPF", []) + msg.get_all("ARC-Authentication-Results", [])
    spf = auth_result(auth, "spf")
    dkim = auth_result(auth, "dkim")
    dmarc = auth_result(auth, "dmarc")

    # Simple spoofing signals
    flags = []
    if return_path and from_addr and return_path.lower() != from_addr.lower():
        flags.append(f"Return-Path ({return_path}) differs from From ({from_addr})")
    if reply_to and from_addr and reply_to.lower() != from_addr.lower():
        flags.append(f"Reply-To ({reply_to}) differs from From ({from_addr})")
    if spf and spf not in ("pass", "neutral", "none"):
        flags.append(f"SPF did not pass (spf={spf})")
    if dmarc and dmarc != "pass":
        flags.append(f"DMARC did not pass (dmarc={dmarc})")

    try:
        date = parsedate_to_datetime(msg.get("Date", "")).strftime("%Y-%m-%d %H:%M:%S %z") if msg.get("Date") else None
    except (ValueError, TypeError):
        date = None

    history.add("headers", from_addr or "(no From)", f"{len(hops)} hops, spf={spf}, dmarc={dmarc}")
    return {
        "from": {"name": from_name or None, "address": from_addr or None, "domain": from_domain},
        "subject": msg.get("Subject"),
        "date": date,
        "to": msg.get("To"),
        "message_id": msg.get("Message-ID"),
        "return_path": return_path or None,
        "reply_to": reply_to or None,
        "auth": {"spf": spf, "dkim": dkim, "dmarc": dmarc},
        "origin": origin,
        "hops": hops,
        "flags": flags,
    }
