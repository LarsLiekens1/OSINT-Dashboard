# Password breach check via Have I Been Pwned "Pwned Passwords" met k-anonymity.
#
# Hoe werkt k-anonymity hier?
# 1. We hashen het wachtwoord met SHA-1  -> 40 hex-tekens, bv. 5BAA61E4C9B93F3F0682250B6CF8331B7EE68FD8
# 2. We sturen ALLEEN de eerste 5 tekens ("5BAA6") naar HIBP.
# 3. HIBP antwoordt met ALLE gelekte hash-suffixen die met die 5 tekens beginnen (honderden).
# 4. Wij vergelijken lokaal of onze eigen suffix in die lijst staat.
# HIBP ziet dus nooit het wachtwoord of de volledige hash, en weet niet welke van de
# honderden kandidaten we zochten. "Add-Padding" voegt nepresultaten toe zodat zelfs
# de grootte van het antwoord niets verraadt.
import hashlib

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import history
import net

router = APIRouter()


class PasswordIn(BaseModel):
    password: str = Field(..., min_length=1, max_length=256)


# POST i.p.v. GET: zo staat het wachtwoord nooit in een URL, logbestand of browsergeschiedenis
@router.post("/password")
async def password_check(body: PasswordIn):
    sha1 = hashlib.sha1(body.password.encode("utf-8")).hexdigest().upper()
    prefix, suffix = sha1[:5], sha1[5:]

    r = await net.get(f"https://api.pwnedpasswords.com/range/{prefix}", headers={"Add-Padding": "true"})
    if r.status_code != 200:
        raise HTTPException(502, f"HIBP gaf een fout (HTTP {r.status_code}).")

    count = 0
    candidates = 0
    for line in r.text.splitlines():
        candidate, _, times = line.partition(":")
        if int(times or 0) == 0:
            continue  # padding-regel (nepresultaat)
        candidates += 1
        if candidate == suffix:
            count = int(times)

    # Het wachtwoord zelf (of de hash) wordt NOOIT opgeslagen, alleen het resultaat
    history.add("password", "(verborgen)", f"gelekt ({count}x)" if count else "niet gelekt")
    return {
        "gelekt": count > 0,
        "aantal keer gezien": count,
        "verstuurd naar HIBP": prefix,
        "kandidaten ontvangen": candidates,
        "sha1 (lokaal)": f"{prefix}{'*' * 35}",  # volledige hash tonen we bewust niet
    }
