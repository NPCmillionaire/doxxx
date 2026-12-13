import phonenumbers

from doxxx.core.phone import phone_info
from doxxx.core.result import Result


async def validate_numberinfo(phone: str) -> Result:
    """Offline number metadata (country, region, carrier, line type). No network."""
    try:
        info = phone_info(phone)
    except (phonenumbers.NumberParseException, ValueError) as e:
        return Result.error(f"Could not parse number: {e}")
    except Exception as e:
        return Result.error(f"Could not parse number: {e}")
    if info.get("valid") != "yes":
        return Result.error("Not a valid, assigned number pattern", extra=info)
    return Result.taken(extra=info)
