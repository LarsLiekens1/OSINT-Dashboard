# Phone number info: parse a number with Google's libphonenumber (Python port "phonenumbers").
# Everything happens offline: the library contains the numbering plans of every country.
import re

import phonenumbers
from fastapi import APIRouter, HTTPException, Query
from phonenumbers import carrier, geocoder, timezone
from phonenumbers import PhoneNumberType as T

import history

router = APIRouter()

PHONE_RE = re.compile(r"^[0-9+()\-.\s/]{3,30}$")

TYPES = {
    T.MOBILE: "mobile", T.FIXED_LINE: "fixed line", T.FIXED_LINE_OR_MOBILE: "fixed line or mobile",
    T.TOLL_FREE: "toll-free", T.PREMIUM_RATE: "premium rate", T.SHARED_COST: "shared cost",
    T.VOIP: "VoIP", T.PERSONAL_NUMBER: "personal number", T.PAGER: "pager", T.UAN: "UAN (company number)",
    T.VOICEMAIL: "voicemail", T.UNKNOWN: "unknown",
}


@router.get("/phone")
def phone_info(number: str = Query(..., max_length=30), region: str = Query("BE", max_length=2)):
    if not PHONE_RE.fullmatch(number.strip()):
        raise HTTPException(400, "Invalid input: only digits, spaces and + ( ) - . / are allowed.")
    region = region.upper()
    if not re.fullmatch(r"[A-Z]{2}", region):
        raise HTTPException(400, "Invalid country code (use 2 letters, e.g. BE).")
    try:
        # region = default country for numbers without +country code (e.g. 0470 12 34 56)
        num = phonenumbers.parse(number, region)
    except phonenumbers.NumberParseException:
        raise HTTPException(400, "This is not a recognisable phone number.")

    fmt = phonenumbers.PhoneNumberFormat
    valid = phonenumbers.is_valid_number(num)
    kind = TYPES.get(phonenumbers.number_type(num), "unknown")
    history.add("phone", phonenumbers.format_number(num, fmt.E164), f"{'valid' if valid else 'invalid'}, {kind}")
    return {
        "valid": valid,
        "possible": phonenumbers.is_possible_number(num),
        "type": kind,
        "country": geocoder.country_name_for_number(num, "en") or None,
        "country code": f"+{num.country_code}",
        "region (ISO)": phonenumbers.region_code_for_number(num),
        "location": geocoder.description_for_number(num, "en") or None,
        "carrier": carrier.name_for_number(num, "en") or None,
        "timezones": list(timezone.time_zones_for_number(num)),
        "E.164": phonenumbers.format_number(num, fmt.E164),
        "international": phonenumbers.format_number(num, fmt.INTERNATIONAL),
        "national": phonenumbers.format_number(num, fmt.NATIONAL),
        "note": "Carrier = original operator; due to number portability it may be different now.",
    }
