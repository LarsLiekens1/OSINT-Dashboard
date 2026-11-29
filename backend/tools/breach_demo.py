# Breach data DEMO: shows what leaked data actually looks like, for a presentation.
#
# IMPORTANT: every record here is FICTIONAL and generated in code. There is no real breach data
# and no external source. The real tools (Email breach, Password breach, Domain recon) use real
# but SAFE data (which breaches, never the passwords). This demo exists so a speaker can show the
# ANATOMY of a leak - what a combolist line or a stealer log contains - without using stolen data
# and without exposing any real person. All emails use reserved example.* domains.
from fastapi import APIRouter, Query

import history

router = APIRouter()

# Fictional people. Nothing here refers to a real person; passwords are deliberately fake.
PERSONAS = [
    {
        "name": "Alex De Mo",
        "email": "alex.demo@example.com",
        "note": "A reused, weak password across many sites: the classic combolist victim.",
        "combolist": [
            {"source": "Collection #1 (2019)", "email": "alex.demo@example.com", "password": "Summer2018!"},
            {"source": "LinkedIn-style dump", "email": "alex.demo@example.com", "password": "Summer2018!"},
            {"source": "Gaming forum dump", "email": "alex.demo@example.com", "password": "alex1995"},
        ],
        "stealer_log": None,
    },
    {
        "name": "Sam Voorbeeld",
        "email": "sam.voorbeeld@example.org",
        "note": "Infected with info-stealer malware: a single log exposes everything the browser stored.",
        "combolist": [
            {"source": "Stealer log (RedLine-style)", "email": "sam.voorbeeld@example.org", "password": "Qwerty123"},
        ],
        "stealer_log": {
            "malware family": "RedLine-style info-stealer (FICTIONAL)",
            "infection date": "2024-02-14 09:41 UTC",
            "machine": "DESKTOP-SAM / Windows 11 / NL",
            "ip at infection": "203.0.113.47 (reserved demo range)",
            "saved logins": [
                {"url": "https://mail.example.com", "login": "sam.voorbeeld@example.org", "password": "Qwerty123"},
                {"url": "https://shop.example.net", "login": "sam.voorbeeld@example.org", "password": "Qwerty123"},
                {"url": "https://bank.example.com", "login": "sam_v", "password": "Spaargeld!2023"},
            ],
            "autofill": {"full name": "Sam Voorbeeld", "phone": "+32 470 00 00 00 (fake)",
                         "address": "Voorbeeldstraat 1, 0000 Demostad"},
            "browser cookies": "312 session cookies captured (can bypass passwords and 2FA)",
            "crypto wallets": "1 browser wallet extension found",
        },
    },
    {
        "name": "Robin Sample",
        "email": "robin.sample@example.net",
        "note": "Good hygiene: unique passwords and a password manager. A leak barely touches them.",
        "combolist": [
            {"source": "Old newsletter breach (2016)", "email": "robin.sample@example.net", "password": "7h!Qz2$kLm9@wX"},
        ],
        "stealer_log": None,
    },
]

FIELDS = {
    "combolist": "A 'combolist' is a plain list of email:password pairs collected from many breaches. "
                 "Attackers feed these into 'credential stuffing': trying the same pair on hundreds of other sites.",
    "stealer log": "Info-stealer malware steals everything a browser saved at once: every login, autofill data "
                   "(name, address, phone), session cookies and crypto wallets. One infection = total exposure.",
    "cookies": "Stolen session cookies let an attacker log in WITHOUT the password and often WITHOUT 2FA, "
               "because the account is already 'logged in'.",
}

LESSONS = [
    "Reusing one password means one breach unlocks all your accounts (see Alex).",
    "A password manager with a unique password per site limits the damage to one account (see Robin).",
    "Info-stealer malware beats strong passwords: it takes them after you type them (see Sam). Keep devices clean.",
    "Turn on 2FA, but know that stolen cookies can still bypass it - sign out of old sessions after a breach.",
]


def mask(pw: str) -> str:
    # Even though these are fake, passwords are masked by default to model good habits
    return pw[0] + "•" * (len(pw) - 1) if pw else ""


def apply_mask(obj):
    # Recursively mask any "password" field
    if isinstance(obj, dict):
        return {k: (mask(v) if k == "password" and isinstance(v, str) else apply_mask(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [apply_mask(x) for x in obj]
    return obj


@router.get("/breach-demo")
def breach_demo(reveal: bool = Query(False)):
    # reveal=true shows the (fake) passwords in full, for the live "this is what they see" moment
    personas = PERSONAS if reveal else [apply_mask(p) for p in PERSONAS]
    history.add("breach-demo", "sample data", f"{len(PERSONAS)} fictional personas")
    return {
        "disclaimer": "ALL DATA BELOW IS FICTIONAL AND GENERATED FOR DEMONSTRATION. "
                      "No real breach data is used; every person and password is made up.",
        "personas": personas,
        "fields": FIELDS,
        "lessons": LESSONS,
    }
