"""Phone number parsing, offline numbering-plan metadata, and bare-target detection."""

import re
from typing import Literal

import phonenumbers
from phonenumbers import carrier, geocoder, shortnumberinfo, timezone

DEFAULT_REGION = "US"

TargetKind = Literal["email", "phone", "username"]

_PHONE_SHAPE = re.compile(r"^\+?[\d\s().-]{7,}$")
_INTL_PHONE_SHAPE = re.compile(r"^\+[\d\s().-]+$")
_EMAIL_SHAPE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_NANP_TOLL_FREE_NPAS = frozenset({"800", "833", "844", "855", "866", "877", "888"})
_NANP_PREMIUM_NPAS = frozenset({"900"})
_NANP_NON_GEO_NPAS = frozenset({"500", "521", "522", "533", "544", "566", "577", "588"})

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


def normalize_region(region: str | None) -> str:
    """Validate and return an uppercase ISO 3166-1 alpha-2 phone region code."""
    if not region:
        return DEFAULT_REGION
    code = region.strip().upper()
    if len(code) != 2 or code not in phonenumbers.SUPPORTED_REGIONS:
        raise ValueError(
            f"Invalid phone region '{region}'. Use a 2-letter ISO country code such as US, GB, CA, or DE."
        )
    return code


def normalize_phone(raw: str, region: str = DEFAULT_REGION) -> str | None:
    """Return the number in E.164 form, or None if it is not a valid number."""
    if not raw or not _PHONE_SHAPE.match(raw.strip()):
        return None
    try:
        parsed = phonenumbers.parse(raw, normalize_region(region))
    except (phonenumbers.NumberParseException, ValueError):
        return None
    if (
        phonenumbers.is_possible_number_with_reason(parsed)
        != phonenumbers.ValidationResult.IS_POSSIBLE
    ):
        return None
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def _format_timezones(parsed: phonenumbers.PhoneNumber) -> str:
    tzs = [
        tz
        for tz in timezone.time_zones_for_number(parsed)
        if tz and tz != timezone.UNKNOWN_TIMEZONE
    ]
    if not tzs:
        return ""
    if len(tzs) > 4:
        return f"{', '.join(tzs[:3])} (+{len(tzs) - 3} more)"
    return ", ".join(tzs)


def classify_number_range(parsed: phonenumbers.PhoneNumber) -> str:
    """Identify well-known special, fictional/drama, toll-free, or reserved ranges offline."""
    national = str(parsed.national_number)
    if parsed.country_code == 1 and len(national) == 10:
        npa, nxx, line = national[:3], national[3:6], national[6:]
        is_drama = nxx == "555" and 100 <= int(line) <= 199
        if npa in _NANP_TOLL_FREE_NPAS:
            base = f"NANP toll-free ({npa})"
            return f"{base} / fictional 555-01xx" if is_drama else base
        if npa in _NANP_PREMIUM_NPAS:
            return f"NANP premium rate ({npa})"
        if npa in _NANP_NON_GEO_NPAS:
            return f"NANP non-geographic / personal ({npa})"
        if is_drama:
            return "fictional / drama range (NANP 555-01xx)"
    elif parsed.country_code == 44:
        # Ofcom UK drama ranges: 020 7946 0xxx, 07700 900xxx, 011x 496 0xxx
        if (
            (national.startswith("2079460") and len(national) == 10)
            or (national.startswith("7700900") and len(national) == 10)
            or (len(national) == 10 and national.startswith("11") and national[3:7] == "4960")
        ):
            return "fictional / drama range (UK Ofcom)"

    num_type = phonenumbers.number_type(parsed)
    if num_type == phonenumbers.PhoneNumberType.TOLL_FREE:
        return "toll-free"
    if num_type == phonenumbers.PhoneNumberType.PREMIUM_RATE:
        return "premium rate"
    if num_type == phonenumbers.PhoneNumberType.VOIP:
        return "voip / virtual"
    if phonenumbers.is_number_geographical(parsed):
        return "geographic"
    return "non-geographic"


def phone_info(number: str, region: str = DEFAULT_REGION) -> dict[str, str]:
    """Offline metadata for an E.164 or national-format phone number."""
    parsed = phonenumbers.parse(number, normalize_region(region))
    info = {
        "country": phonenumbers.region_code_for_number(parsed) or "",
        "region": geocoder.description_for_number(parsed, "en"),
        "carrier": carrier.name_for_number(parsed, "en"),
        "line_type": _LINE_TYPES.get(phonenumbers.number_type(parsed), "unknown"),
        "timezones": _format_timezones(parsed),
        "international": phonenumbers.format_number(
            parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL
        ),
        "national": phonenumbers.format_number(
            parsed, phonenumbers.PhoneNumberFormat.NATIONAL
        ),
        "valid": "yes" if phonenumbers.is_valid_number(parsed) else "no",
    }
    return {k: v for k, v in info.items() if v}


def numbering_plan_info(number: str, region: str = DEFAULT_REGION) -> dict[str, str]:
    """Deep offline numbering-plan breakdown, formatting variants, and range classification."""
    reg = normalize_region(region)
    parsed = phonenumbers.parse(number, reg)
    detected_region = phonenumbers.region_code_for_number(parsed) or ""
    is_possible = (
        phonenumbers.is_possible_number_with_reason(parsed)
        == phonenumbers.ValidationResult.IS_POSSIBLE
    )
    info: dict[str, str] = {
        "e164": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
        "rfc3966": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.RFC3966),
        "country_calling_code": f"+{parsed.country_code}",
        "geographical": "yes" if phonenumbers.is_number_geographical(parsed) else "no",
        "range_classification": classify_number_range(parsed),
        "possible": "yes" if is_possible else "no",
        "valid": "yes" if phonenumbers.is_valid_number(parsed) else "no",
    }

    national_digits = str(parsed.national_number)
    if parsed.country_code == 1 and len(national_digits) == 10:
        info["nanp_npa"] = national_digits[:3]
        info["nanp_nxx"] = national_digits[3:6]
        info["nanp_line"] = national_digits[6:]

    check_region = detected_region or reg
    if shortnumberinfo.is_possible_short_number_for_region(parsed, check_region):
        info["short_number"] = "yes"
        if shortnumberinfo.is_emergency_number(national_digits, check_region):
            info["emergency_number"] = "yes"

    return {k: v for k, v in info.items() if v}


def detect_target_kind(raw: str, region: str = DEFAULT_REGION) -> tuple[TargetKind, str]:
    """Guess whether a bare CLI target is an email, phone number or username."""
    value = raw.strip()
    if value.startswith("@") and "@" not in value[1:]:
        return "username", value[1:]
    if _EMAIL_SHAPE.match(value):
        return "email", value
    if _INTL_PHONE_SHAPE.match(value) and any(c.isdigit() for c in value):
        return "phone", value
    if (
        _PHONE_SHAPE.match(value)
        and sum(c.isdigit() for c in value) >= 7
        and normalize_phone(value, region=region) is not None
    ):
        return "phone", value
    return "username", value
