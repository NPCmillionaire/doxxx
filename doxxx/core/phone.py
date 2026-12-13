"""Phone number parsing and bare-target type detection."""

import re
from typing import Literal

import phonenumbers
from phonenumbers import carrier, geocoder, timezone

DEFAULT_REGION = "US"

TargetKind = Literal["email", "phone", "username"]

_PHONE_SHAPE = re.compile(r"^\+?[\d\s().-]{7,}$")
_EMAIL_SHAPE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_LINE_TYPES = {
    phonenumbers.PhoneNumberType.FIXED_LINE: "fixed line",
    phonenumbers.PhoneNumberType.MOBILE: "mobile",
    phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "fixed line or mobile",
    phonenumbers.PhoneNumberType.TOLL_FREE: "toll free",
    phonenumbers.PhoneNumberType.PREMIUM_RATE: "premium rate",
    phonenumbers.PhoneNumberType.SHARED_COST: "shared cost",
    phonenumbers.PhoneNumberType.VOIP: "voip",
    phonenumbers.PhoneNumberType.PERSONAL_NUMBER: "personal number",
    phonenumbers.PhoneNumberType.PAGER: "pager",
    phonenumbers.PhoneNumberType.UAN: "uan",
    phonenumbers.PhoneNumberType.VOICEMAIL: "voicemail",
}


def normalize_phone(raw: str, region: str = DEFAULT_REGION) -> str | None:
    """Return the number in E.164 form, or None if it is not a valid number."""
    if not raw or not _PHONE_SHAPE.match(raw.strip()):
        return None
    try:
        parsed = phonenumbers.parse(raw, region)
    except phonenumbers.NumberParseException:
        return None
    if not phonenumbers.is_possible_number(parsed):
        return None
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def phone_info(e164: str) -> dict[str, str]:
    """Offline metadata for an E.164 number."""
    parsed = phonenumbers.parse(e164, None)
    info = {
        "country": phonenumbers.region_code_for_number(parsed) or "",
        "region": geocoder.description_for_number(parsed, "en"),
        "carrier": carrier.name_for_number(parsed, "en"),
        "line_type": _LINE_TYPES.get(phonenumbers.number_type(parsed), "unknown"),
        "timezones": ", ".join(timezone.time_zones_for_number(parsed)),
        "international": phonenumbers.format_number(
            parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL
        ),
        "valid": "yes" if phonenumbers.is_valid_number(parsed) else "no",
    }
    return {k: v for k, v in info.items() if v}


def detect_target_kind(raw: str) -> tuple[TargetKind, str]:
    """Guess whether a bare CLI target is an email, phone number or username."""
    value = raw.strip()
    if value.startswith("@") and "@" not in value[1:]:
        return "username", value[1:]
    if _EMAIL_SHAPE.match(value):
        return "email", value
    if _PHONE_SHAPE.match(value) and sum(c.isdigit() for c in value) >= 7:
        return "phone", value
    return "username", value
