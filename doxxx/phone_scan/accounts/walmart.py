"""Walmart account lookup by US phone number.

Queries Walmart's GetLoginOptions GraphQL step (loginIdType=PHONE_NUMBER)
before any password or OTP challenge. Sends nothing to the phone number.
"""

import base64
import hashlib
import json
import secrets
import uuid

from doxxx.core.impersonate import impersonate_request_async
from doxxx.core.phone_exposure import parse_nanp_parts
from doxxx.core.result import Result

URL = "https://identity.walmart.com/orchestra/idp/graphql"
SHOW_URL = "https://walmart.com"


def _pkce_challenge() -> str:
    verifier = secrets.token_urlsafe(32)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").replace("=", "")


async def validate_walmart(phone: str) -> Result:
    parts = parse_nanp_parts(phone, supported_regions=frozenset({"US"}))
    if not parts:
        return Result.error("US numbers only", url=SHOW_URL)
    digits = "".join(parts)

    uid = str(uuid.uuid4()).replace("-", "")
    trace_id = f"00-{uid[:32]}-{uid[:16]}-00"
    corr_id = secrets.token_urlsafe(24)
    challenge = _pkce_challenge()
    page_url = (
        "https://identity.walmart.com/account/login?"
        "scope=openid%20email%20offline_access"
        "&redirect_uri=https%3A%2F%2Fwww.walmart.com%2Faccount%2FverifyToken"
        "&client_id=5f3fb121-076a-45f6-9587-249f0bc160ff"
        f"&tenant_id=elh9ie&code_challenge={challenge}&state=%2Faccount%2Fdelete-account"
    )

    payload = {
        "query": (
            "query GetLoginOptions($input:UserOptionsInput!){"
            "getLoginOptions(input:$input){"
            "loginOptions{loginId loginIdType signInPreference loginPreference}"
            "errors{code message version}}}"
        ),
        "variables": {
            "input": {
                "loginId": digits,
                "loginIdType": "PHONE_NUMBER",
                "ssoOptions": {
                    "wasConsentCaptured": True,
                    "callbackUrl": "https://www.walmart.com/account/verifyToken",
                    "clientId": "5f3fb121-076a-45f6-9587-249f0bc160ff",
                    "scope": "openid email offline_access",
                    "state": "/account/delete-account",
                    "challenge": challenge,
                },
            }
        },
    }

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "x-o-mart": "B2C",
        "x-o-gql-query": "query GetLoginOptions",
        "x-o-segment": "oaoh",
        "traceparent": trace_id,
        "wm_mp": "true",
        "x-apollo-operation-name": "GetLoginOptions",
        "tenant-id": "elh9ie",
        "wm_qos.correlation_id": corr_id,
        "x-o-platform": "rweb",
        "accept-language": "en-US",
        "x-o-ccm": "server",
        "x-o-bu": "WALMART-US",
        "wm_page_url": page_url,
        "x-o-correlation-id": corr_id,
        "origin": "https://identity.walmart.com",
        "referer": page_url,
    }

    try:
        await impersonate_request_async(
            page_url,
            headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            },
            allow_redirects=True,
        )
        response = await impersonate_request_async(
            URL, "POST", data=json.dumps(payload), headers=headers
        )
    except Exception as e:
        return Result.error(e, url=SHOW_URL)

    if response.status_code == 429:
        return Result.error("Rate limited", url=SHOW_URL)
    if response.status_code == 412:
        return Result.error("Blocked by Walmart bot protection (412)", url=SHOW_URL)
    if response.status_code != 200:
        return Result.error(f"HTTP Error: {response.status_code}", url=SHOW_URL)

    try:
        data = response.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response", url=SHOW_URL)
    if not isinstance(data, dict):
        return Result.error("Unexpected response format", url=SHOW_URL)

    errors = data.get("errors") or []
    if errors and any(
        isinstance(err, dict) and "STEP_UP_REQUIRED" in str(err.get("message", ""))
        for err in errors
    ):
        return Result.taken(url=SHOW_URL)

    login_data = (data.get("data") or {}).get("getLoginOptions")
    if not isinstance(login_data, dict):
        return Result.error("GraphQL getLoginOptions returned null", url=SHOW_URL)

    login_options = login_data.get("loginOptions") or {}
    login_errors = login_data.get("errors") or []

    if any(
        isinstance(err, dict) and err.get("code") in ("PHONE_NUMBER_INVALID", "LOGIN_ID_INVALID")
        for err in login_errors
    ):
        return Result.available(url=SHOW_URL)

    pref = login_options.get("signInPreference", "") if isinstance(login_options, dict) else ""
    if pref in ("PASSWORD", "CHOICE", "OTP"):
        if any(
            isinstance(err, dict) and err.get("code") == "COMPROMISED"
            for err in login_errors
        ):
            return Result.taken("Account flagged as compromised", url=SHOW_URL)
        return Result.taken(url=SHOW_URL)
    if pref == "CREATE":
        return Result.available(url=SHOW_URL)

    return Result.error("Unexpected response structure", url=SHOW_URL)
