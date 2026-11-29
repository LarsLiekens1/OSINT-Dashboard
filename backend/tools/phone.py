# Phone number info: parse een nummer met Google's libphonenumber (Python-port "phonenumbers").
# Alles gebeurt offline: de library bevat de nummerplannen van alle landen.
import re

import phonenumbers
from fastapi import APIRouter, HTTPException, Query
from phonenumbers import carrier, geocoder, timezone
from phonenumbers import PhoneNumberType as T

import history

router = APIRouter()

PHONE_RE = re.compile(r"^[0-9+()\-.\s/]{3,30}$")

TYPES = {
    T.MOBILE: "mobiel", T.FIXED_LINE: "vaste lijn", T.FIXED_LINE_OR_MOBILE: "vast of mobiel",
    T.TOLL_FREE: "gratis nummer", T.PREMIUM_RATE: "betaalnummer (premium)", T.SHARED_COST: "gedeelde kosten",
    T.VOIP: "VoIP", T.PERSONAL_NUMBER: "persoonlijk nummer", T.PAGER: "pager", T.UAN: "UAN (bedrijfsnummer)",
    T.VOICEMAIL: "voicemail", T.UNKNOWN: "onbekend",
}


@router.get("/phone")
def phone_info(number: str = Query(..., max_length=30), region: str = Query("BE", max_length=2)):
    if not PHONE_RE.fullmatch(number.strip()):
        raise HTTPException(400, "Ongeldige invoer: alleen cijfers, spaties en + ( ) - . / toegelaten.")
    region = region.upper()
    if not re.fullmatch(r"[A-Z]{2}", region):
        raise HTTPException(400, "Ongeldige landcode (gebruik 2 letters, bv. BE).")
    try:
        # region = standaardland voor nummers zonder +landcode (bv. 0470 12 34 56)
        num = phonenumbers.parse(number, region)
    except phonenumbers.NumberParseException:
        raise HTTPException(400, "Dit is geen herkenbaar telefoonnummer.")

    fmt = phonenumbers.PhoneNumberFormat
    valid = phonenumbers.is_valid_number(num)
    kind = TYPES.get(phonenumbers.number_type(num), "onbekend")
    history.add("phone", phonenumbers.format_number(num, fmt.E164), f"{'geldig' if valid else 'ongeldig'}, {kind}")
    return {
        "geldig": valid,
        "mogelijk": phonenumbers.is_possible_number(num),
        "type": kind,
        "land": geocoder.country_name_for_number(num, "nl") or None,
        "landcode": f"+{num.country_code}",
        "regio (ISO)": phonenumbers.region_code_for_number(num),
        "locatie": geocoder.description_for_number(num, "nl") or None,
        "provider": carrier.name_for_number(num, "nl") or None,
        "tijdzones": list(timezone.time_zones_for_number(num)),
        "E.164": phonenumbers.format_number(num, fmt.E164),
        "internationaal": phonenumbers.format_number(num, fmt.INTERNATIONAL),
        "nationaal": phonenumbers.format_number(num, fmt.NATIONAL),
        "opmerking": "Provider = oorspronkelijke operator; door nummeroverdraagbaarheid kan dit nu anders zijn.",
    }
