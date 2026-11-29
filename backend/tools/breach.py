# Email breach check: which known data breaches does an email address appear in?
# Uses XposedOrNot (free, no API key). We only get breach names, dates and which data
# types were exposed -> NEVER the actual passwords. For that reason this is safe and ethical:
# it tells you WHERE to change your password, not what anyone's password is.
import re

from fastapi import APIRouter, HTTPException, Query

import history
import net
import validate

router = APIRouter()

ANALYTICS = "https://api.xposedornot.com/v1/breach-analytics"

# Same practical email format check as the email tool
LOCAL_RE = re.compile(r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*$")

# How passwords were stored in a breach -> readable label (higher = worse)
PASSWORD_RISK = {
    "plaintext": "plaintext (very bad)",
    "easytocrack": "weakly hashed (crackable)",
    "hardtocrack": "strongly hashed",
    "unknown": "unknown",
}


def valid_email(email: str) -> str:
    local, sep, domain_part = email.rpartition("@")
    if not sep or not local or len(email) > 254 or len(local) > 64 or not LOCAL_RE.fullmatch(local):
        raise HTTPException(400, "Invalid email format, e.g. name@example.com.")
    try:
        domain = validate.domain(domain_part)
    except HTTPException:
        raise HTTPException(400, "Invalid domain in the email address.")
    return f"{local}@{domain}"


def parse_breach(b: dict) -> dict:
    # Turn one raw XposedOrNot breach into a clean, flat object for the UI
    data = [d.strip() for d in (b.get("xposed_data") or "").split(";") if d.strip()]
    return {
        "name": b.get("breach"),
        "domain": b.get("domain") or None,
        "date": str(b.get("xposed_date") or "") or None,
        "records": b.get("xposed_records") or None,
        "industry": b.get("industry") or None,
        "exposed_data": data,
        "exposed_passwords": any("password" in d.lower() for d in data),
        "password_storage": PASSWORD_RISK.get((b.get("password_risk") or "").lower(), b.get("password_risk") or None),
        "verified": b.get("verified") == "Yes",
        "description": (b.get("details") or "").strip()[:600] or None,
        "logo": b.get("logo") or None,
    }


@router.get("/breach")
async def breach_check(email: str = Query(..., max_length=320)):
    email = valid_email(email.strip())

    r = await net.get(ANALYTICS, params={"email": email}, timeout=25)
    # XposedOrNot answers 404 (or an {"Error": ...} body) when the email is not in any breach
    if r.status_code == 404:
        data = {}
    elif r.status_code != 200:
        raise HTTPException(502, f"XposedOrNot returned an error (HTTP {r.status_code}).")
    else:
        try:
            data = r.json()
        except ValueError:
            raise HTTPException(502, "Invalid response from XposedOrNot.")
        if "Error" in data:
            data = {}

    raw = (data.get("ExposedBreaches") or {}).get("breaches_details") or []
    breaches = [parse_breach(b) for b in raw]
    # Newest first, then biggest breach first
    breaches.sort(key=lambda b: (b["date"] or "", b["records"] or 0), reverse=True)

    # Collect every unique data type that leaked across all breaches
    all_types = sorted({d for b in breaches for d in b["exposed_data"]})
    exposed_passwords = any(b["exposed_passwords"] for b in breaches)
    risk = (data.get("BreachMetrics") or {}).get("risk") or [{}]
    risk = risk[0] if risk else {}

    summary = f"{len(breaches)} breaches" + (", passwords exposed" if exposed_passwords else "") if breaches else "no breaches found"
    history.add("breach", email, summary)

    return {
        "email": email,
        "breached": bool(breaches),
        "count": len(breaches),
        "risk label": risk.get("risk_label"),
        "risk score": risk.get("risk_score"),
        "passwords exposed": exposed_passwords,
        "exposed data types": all_types,
        "breaches": breaches,
        "note": "Shows WHICH breaches your email is in, never the actual passwords. "
                "Change your password on every site listed, especially where passwords were exposed.",
    }
