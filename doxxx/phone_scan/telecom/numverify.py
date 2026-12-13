"""Numverify (APILayer) carrier & line-type lookup (bring your own API key).

Environment variables (or ``api_keys`` entries in config.json):
- ``NUMVERIFY_API_KEY``
- Optional: ``NUMVERIFY_USE_HTTP=1`` for legacy free-tier plans without HTTPS.
"""

import os

import httpx

from doxxx.core.helpers import get_api_key
from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

SHOW_URL = "https://numverify.com"


async def validate_numverify(phone: str) -> Result:
    api_key = get_api_key("NUMVERIFY_API_KEY", "numverify_api_key")
    if not api_key:
        return Result.error(
            "API key not configured (set NUMVERIFY_API_KEY)",
            url=SHOW_URL,
        )

    e164 = normalize_phone(phone)
    if not e164:
        return Result.error(f"Invalid phone number: {phone}", url=SHOW_URL)

    scheme = "http" if os.environ.get("NUMVERIFY_USE_HTTP") == "1" else "https"
    url = f"{scheme}://apilayer.net/api/validate"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                url,
                params={"access_key": api_key, "number": e164.lstrip("+"), "format": 1},
            )
    except Exception as e:
        return Result.error(str(e).replace(api_key, "***"), url=SHOW_URL)

    if resp.status_code == 429:
        return Result.error("Numverify API rate limited", url=SHOW_URL)
    if resp.status_code != 200:
        return Result.error(f"Numverify API error: HTTP {resp.status_code}", url=SHOW_URL)

    try:
        data = resp.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response from Numverify", url=SHOW_URL)
    if not isinstance(data, dict):
        return Result.error("Unexpected response format from Numverify", url=SHOW_URL)

    if data.get("success") is False:
        err = data.get("error") or {}
        info = err.get("info") if isinstance(err, dict) else "API request failed"
        return Result.error(f"Numverify error: {info}", url=SHOW_URL)

    valid = data.get("valid")
    extra = {
        "country": data.get("country_code"),
        "country_name": data.get("country_name"),
        "location": data.get("location"),
        "carrier": data.get("carrier"),
        "line_type": data.get("line_type"),
        "international": data.get("international_format"),
        "local": data.get("local_format"),
    }

    if valid is True:
        return Result.taken(url=SHOW_URL, extra=extra)
    if valid is False:
        return Result.available(url=SHOW_URL, extra=extra)
    return Result.error("Numverify response missing 'valid' flag", url=SHOW_URL)
