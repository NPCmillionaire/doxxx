"""IPQualityScore phone reputation, VoIP, and fraud-risk lookup (bring your own API key).

Environment variables (or ``api_keys`` entries in config.json):
- ``IPQS_API_KEY``

Reports telecom, VoIP, disposable/prepaid, active-line, and abuse/spam risk
signals only — never personal owner names or associated emails.
"""

from urllib.parse import quote

import httpx

from doxxx.core.helpers import get_api_key
from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

SHOW_URL = "https://www.ipqualityscore.com/phone-number-validator"
ENDPOINT = "https://www.ipqualityscore.com/api/json/phone/{api_key}/{phone}"


async def validate_ipqualityscore(phone: str) -> Result:
    api_key = get_api_key("IPQS_API_KEY", "ipqs_api_key")
    if not api_key:
        return Result.error(
            "API key not configured (set IPQS_API_KEY)",
            url=SHOW_URL,
        )

    e164 = normalize_phone(phone)
    if not e164:
        return Result.error(f"Invalid phone number: {phone}", url=SHOW_URL)

    url = ENDPOINT.format(
        api_key=quote(api_key, safe=""),
        phone=quote(e164, safe=""),
    )
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url)
    except Exception as e:
        return Result.error(str(e).replace(api_key, "***"), url=SHOW_URL)

    if resp.status_code in (401, 403):
        return Result.error("IPQualityScore authentication failed", url=SHOW_URL)
    if resp.status_code == 429:
        return Result.error("IPQualityScore API rate limited", url=SHOW_URL)
    if resp.status_code != 200:
        return Result.error(f"IPQualityScore API error: HTTP {resp.status_code}", url=SHOW_URL)

    try:
        data = resp.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response from IPQualityScore", url=SHOW_URL)
    if not isinstance(data, dict):
        return Result.error("Unexpected response format from IPQualityScore", url=SHOW_URL)

    if data.get("success") is False:
        msg = str(data.get("message") or "API request failed").replace(api_key, "***")
        return Result.error(f"IPQualityScore error: {msg}", url=SHOW_URL)

    valid = data.get("valid")
    extra = {
        "active": data.get("active"),
        "fraud_score": data.get("fraud_score"),
        "risky": data.get("risky"),
        "recent_abuse": data.get("recent_abuse"),
        "spammer": data.get("spammer"),
        "voip": data.get("VOIP"),
        "prepaid": data.get("prepaid"),
        "leaked": data.get("leaked"),
        "do_not_call": data.get("do_not_call"),
        "carrier": data.get("carrier"),
        "line_type": data.get("line_type"),
        "country": data.get("country"),
        "region": data.get("region"),
        "city": data.get("city"),
    }

    if valid is True:
        return Result.taken(url=SHOW_URL, extra=extra)
    if valid is False:
        return Result.available(url=SHOW_URL, extra=extra)
    return Result.error("IPQualityScore response missing 'valid' flag", url=SHOW_URL)
