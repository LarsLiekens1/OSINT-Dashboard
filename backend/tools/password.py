# Password breach check via Have I Been Pwned "Pwned Passwords" using k-anonymity.
#
# How does k-anonymity work here?
# 1. We hash the password with SHA-1  -> 40 hex characters, e.g. 5BAA61E4C9B93F3F0682250B6CF8331B7EE68FD8
# 2. We send ONLY the first 5 characters ("5BAA6") to HIBP.
# 3. HIBP answers with ALL leaked hash suffixes that start with those 5 characters (hundreds).
# 4. We check locally whether our own suffix is in that list.
# So HIBP never sees the password or the full hash, and doesn't know which of the
# hundreds of candidates we were looking for. "Add-Padding" adds fake results so that
# even the size of the response reveals nothing.
import hashlib

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

import history
import net

router = APIRouter()


class PasswordIn(BaseModel):
    password: str = Field(..., min_length=1, max_length=256)


# POST instead of GET: this way the password never ends up in a URL, log file or browser history
@router.post("/password")
async def password_check(body: PasswordIn):
    sha1 = hashlib.sha1(body.password.encode("utf-8")).hexdigest().upper()
    prefix, suffix = sha1[:5], sha1[5:]

    r = await net.get(f"https://api.pwnedpasswords.com/range/{prefix}", headers={"Add-Padding": "true"})
    if r.status_code != 200:
        raise HTTPException(502, f"HIBP returned an error (HTTP {r.status_code}).")

    count = 0
    candidates = 0
    for line in r.text.splitlines():
        candidate, _, times = line.partition(":")
        if int(times or 0) == 0:
            continue  # padding line (fake result)
        candidates += 1
        if candidate == suffix:
            count = int(times)

    # The password itself (or its hash) is NEVER stored, only the result
    history.add("password", "(hidden)", f"breached ({count}x)" if count else "not breached")
    return {
        "breached": count > 0,
        "times seen": count,
        "sent to HIBP": prefix,
        "candidates received": candidates,
        "sha1 (local)": f"{prefix}{'*' * 35}",  # we deliberately don't show the full hash
    }
