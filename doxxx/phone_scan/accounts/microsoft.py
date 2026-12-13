"""Microsoft account lookup by phone number.

Uses the sign-in page's credential-type check, which answers whether an
identifier belongs to a Microsoft account before any password or code step.
It sends nothing to the number.
"""

from doxxx.core.impersonate import impersonate_request_async
from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

URL = "https://login.microsoftonline.com/common/GetCredentialType"
SHOW_URL = "https://login.live.com"

# IfExistsResult: 0 = exists, 1 = does not exist, 5 = exists (other Microsoft
# identity provider), 6 = exists in both. Anything else is not a verdict.
_FOUND = {0, 5, 6}
_NOT_FOUND = {1}


async def validate_microsoft(phone: str) -> Result:
    normalized = normalize_phone(phone)
    if not normalized:
        return Result.error(f"Invalid phone number: {phone}", url=SHOW_URL)
    payload = {
        "username": normalized,
        "isOtherIdpSupported": True,
        "checkPhones": True,
        "isRemoteNGCSupported": True,
        "isCookieBannerShown": False,
        "isFidoSupported": True,
        "forceotclogin": False,
        "isExternalFederationDisallowed": False,
        "isRemoteConnectSupported": False,
        "federationFlags": 0,
        "isSignup": False,
        "flowToken": "",
        "isAccessPassSupported": True,
    }
    try:
        r = await impersonate_request_async(URL, "POST", json=payload)
    except Exception as e:
        return Result.error(e, url=SHOW_URL)

    if r.status_code == 429:
        return Result.error("Rate limited", url=SHOW_URL)
    if r.status_code != 200:
        return Result.error(f"HTTP Error: {r.status_code}", url=SHOW_URL)
    try:
        data = r.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response", url=SHOW_URL)
    if not isinstance(data, dict):
        return Result.error("Unexpected response format", url=SHOW_URL)

    if data.get("ThrottleStatus") == 1:
        return Result.error("Throttled by Microsoft, retry later", url=SHOW_URL)

    exists = data.get("IfExistsResult")
    if exists in _NOT_FOUND:
        return Result.available(url=SHOW_URL)
    if exists in _FOUND:
        return Result.taken(url=SHOW_URL)
    return Result.error(f"Unrecognized IfExistsResult: {exists}", url=SHOW_URL)
