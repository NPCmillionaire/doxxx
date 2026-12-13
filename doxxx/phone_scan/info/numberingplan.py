"""Offline numbering-plan breakdown, formatting variants, and special range detection."""

import phonenumbers

from doxxx.core.phone import numbering_plan_info
from doxxx.core.result import Result


async def validate_numberingplan(phone: str) -> Result:
    """Offline numbering-plan intelligence (E.164, RFC 3966, NANP NPA/NXX, range type)."""
    try:
        info = numbering_plan_info(phone)
    except (phonenumbers.NumberParseException, ValueError) as e:
        return Result.error(f"Could not parse number: {e}")
    except Exception as e:
        return Result.error(f"Could not parse number: {e}")
    if info.get("possible") != "yes":
        return Result.error("Not a possible phone number pattern", extra=info)
    return Result.taken(extra=info)
