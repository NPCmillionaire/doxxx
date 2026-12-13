"""AbstractAPI Phone Validation lookup (bring your own API key).

Environment variables (or ``api_keys`` entries in config.json):
- ``ABSTRACTAPI_PHONE_KEY``
"""

import httpx

from doxxx.core.helpers import get_api_key
from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

SHOW_URL = "https://www.abstractapi.com/api/phone-validation-api"
ENDPOINT = "https://phonevalidation.abstractapi.com/v1/"


async def validate_abstractapi(phone: str) -> Result:
    api_key = get_api_key("ABSTRACTAPI_PHONE_KEY", "abstractapi_phone_key")
    if not api_key:
        return Result.error(
            "API key not configured (set ABSTRACTAPI_PHONE_KEY)",
            url=SHOW_URL,
        )

    e164 = normalize_phone(phone)
    if not e164:
        return Result.error(f"Invalid phone number: {phone}", url=SHOW_URL)

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                ENDPOINT,
                params={"api_key": api_key, "phone": e164},
            )
    except Exception as e:
        return Result.error(str(e).replace(api_key, "***"), url=SHOW_URL)

    if resp.status_code in (401, 403):
        return Result.error("AbstractAPI authentication failed", url=SHOW_URL)
    if resp.status_code == 429:
        return Result.error("AbstractAPI rate limited", url=SHOW_URL)
    if resp.status_code != 200:
        return Result.error(f"AbstractAPI error: HTTP {resp.status_code}", url=SHOW_URL)

    try:
        data = resp.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response from AbstractAPI", url=SHOW_URL)
    if not isinstance(data, dict):
        return Result.error("Unexpected response format from AbstractAPI", url=SHOW_URL)

    valid = data.get("valid")
    country_raw = data.get("country")
    country_obj: dict = country_raw if isinstance(country_raw, dict) else {}
    fmt_raw = data.get("format")
    fmt_obj: dict = fmt_raw if isinstance(fmt_raw, dict) else {}

    extra = {
        "country": country_obj.get("code"),
        "country_name": country_obj.get("name"),
        "location": data.get("location"),
        "carrier": data.get("carrier"),
        "line_type": data.get("type"),
        "international": fmt_obj.get("international"),
        "local": fmt_obj.get("local"),
    }

    if valid is True:
        return Result.taken(url=SHOW_URL, extra=extra)
    if valid is False:
        return Result.available(url=SHOW_URL, extra=extra)
    return Result.error("AbstractAPI response missing 'valid' flag", url=SHOW_URL)
