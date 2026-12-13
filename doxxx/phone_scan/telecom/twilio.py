"""Twilio Lookup v2 telecom intelligence (bring your own API credentials).

Environment variables (or ``api_keys`` entries in config.json):
- ``TWILIO_ACCOUNT_SID``
- ``TWILIO_AUTH_TOKEN``

Requests ``line_type_intelligence`` only (carrier, line type, MCC/MNC, country,
validity) — never personal caller names.
"""

from urllib.parse import quote

import httpx

from doxxx.core.helpers import get_api_key
from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

SHOW_URL = "https://www.twilio.com/docs/lookup/v2-api"
ENDPOINT = "https://lookups.twilio.com/v2/PhoneNumbers/{phone}"


async def validate_twilio(phone: str) -> Result:
    sid = get_api_key("TWILIO_ACCOUNT_SID", "twilio_account_sid")
    token = get_api_key("TWILIO_AUTH_TOKEN", "twilio_auth_token")
    if not sid or not token:
        return Result.error(
            "API key not configured (set TWILIO_ACCOUNT_SID & TWILIO_AUTH_TOKEN)",
            url=SHOW_URL,
        )

    e164 = normalize_phone(phone)
    if not e164:
        return Result.error(f"Invalid phone number: {phone}", url=SHOW_URL)

    url = ENDPOINT.format(phone=quote(e164, safe=""))
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                url,
                params={"Fields": "line_type_intelligence"},
                auth=(sid, token),
            )
    except Exception as e:
        msg = str(e).replace(token, "***").replace(sid, "***")
        return Result.error(msg, url=SHOW_URL)

    if resp.status_code in (401, 403):
        return Result.error("Twilio authentication failed (check SID/token)", url=SHOW_URL)
    if resp.status_code == 404:
        return Result.available(url=SHOW_URL)
    if resp.status_code == 429:
        return Result.error("Twilio API rate limited", url=SHOW_URL)
    if resp.status_code != 200:
        return Result.error(f"Twilio API error: HTTP {resp.status_code}", url=SHOW_URL)

    try:
        data = resp.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response from Twilio", url=SHOW_URL)
    if not isinstance(data, dict):
        return Result.error("Unexpected response format from Twilio", url=SHOW_URL)

    valid = data.get("valid")
    lti = data.get("line_type_intelligence") or {}
    if not isinstance(lti, dict):
        lti = {}

    extra = {
        "country": data.get("country_code"),
        "carrier": lti.get("carrier_name"),
        "line_type": lti.get("type"),
        "mcc": lti.get("mobile_country_code"),
        "mnc": lti.get("mobile_network_code"),
        "valid": "yes" if valid else "no",
    }

    if valid is True:
        return Result.taken(url=SHOW_URL, extra=extra)
    if valid is False:
        return Result.available(url=SHOW_URL, extra=extra)
    return Result.error("Twilio response missing 'valid' flag", url=SHOW_URL)
