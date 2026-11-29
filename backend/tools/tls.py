# TLS certificate inspector: connect to a domain over HTTPS and read its certificate.
# Shows the issuer, validity, days left, and all covered hostnames (SANs) - useful to discover
# other domains a certificate serves. Runs the blocking socket work in a thread.
import asyncio
import socket
import ssl
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query

import history
import validate


def fetch_cert(host: str, port: int = 443) -> dict:
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=10) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as ssock:
            cert = ssock.getpeercert()
            cipher = ssock.cipher()
            version = ssock.version()
    return {"cert": cert, "cipher": cipher, "version": version}


def flatten(pairs) -> dict:
    # ((('commonName','x'),), (('organizationName','y'),)) -> {'commonName':'x', ...}
    out = {}
    for rdn in pairs or ():
        for key, value in rdn:
            out[key] = value
    return out


def parse_dt(value: str) -> datetime:
    return datetime.strptime(value, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)


router = APIRouter()


@router.get("/tls")
async def tls_inspect(domain: str = Query(..., max_length=260)):
    host = validate.domain(domain)
    try:
        data = await asyncio.wait_for(asyncio.to_thread(fetch_cert, host), timeout=12)
    except (socket.gaierror,) :
        raise HTTPException(404, f"Could not resolve {host}.")
    except ssl.SSLCertVerificationError as e:
        raise HTTPException(502, f"Certificate did not verify: {e.verify_message or 'unknown reason'}.")
    except (ConnectionRefusedError, OSError, asyncio.TimeoutError):
        raise HTTPException(502, f"Could not connect to {host} on port 443 (no HTTPS?).")

    cert = data["cert"]
    subject = flatten(cert.get("subject"))
    issuer = flatten(cert.get("issuer"))
    sans = [v for t, v in cert.get("subjectAltName", []) if t == "DNS"]
    not_before = parse_dt(cert["notBefore"])
    not_after = parse_dt(cert["notAfter"])
    days_left = (not_after - datetime.now(timezone.utc)).days

    history.add("tls", host, f"{issuer.get('organizationName', '?')}, {len(sans)} SANs, {days_left}d left")
    return {
        "host": host,
        "subject": subject.get("commonName") or subject,
        "issuer": issuer.get("organizationName") or issuer.get("commonName"),
        "valid_from": not_before.strftime("%Y-%m-%d"),
        "valid_until": not_after.strftime("%Y-%m-%d"),
        "days_left": days_left,
        "expired": days_left < 0,
        "serial": cert.get("serialNumber"),
        "tls_version": data["version"],
        "cipher": data["cipher"][0] if data["cipher"] else None,
        "san_count": len(sans),
        "sans": sorted(sans),
    }
