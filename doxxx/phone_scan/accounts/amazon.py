"""Amazon account lookup by phone number.

Probes step 1 of Amazon's sign-in flow (/ap/signin or /ax/claim), which checks
whether an identifier maps to an account before any password or OTP step.
Sends nothing to the phone number; returns an error on CAPTCHA challenges.
"""

from html import unescape
import re

import httpx

from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

SHOW_URL = "https://www.amazon.com"

_SIGNIN_URL = (
    "https://www.amazon.com/ap/signin?"
    "openid.pape.max_auth_age=0"
    "&openid.return_to=https%3A%2F%2Fwww.amazon.com%2F"
    "%3F_encoding%3DUTF8%26ref_%3Dnav_ya_signin"
    "&openid.identity=http%3A%2F%2Fspecs.openid.net%2Fauth%2F2.0%2Fidentifier_select"
    "&openid.assoc_handle=usflex"
    "&openid.mode=checkid_setup"
    "&openid.claimed_id=http%3A%2F%2Fspecs.openid.net%2Fauth%2F2.0%2Fidentifier_select"
    "&openid.ns=http%3A%2F%2Fspecs.openid.net%2Fauth%2F2.0"
)

_CAPTCHA_MARKERS = ("captcha", "type the characters", "robot check", "opf-captcha")
_FOUND_MARKERS = ('id="auth-password-missing-alert"', 'name="password"', 'id="ap_password"')
_NOT_FOUND_MARKERS = (
    "we cannot find an account",
    "we couldn't find an account",
    "no account found",
    "doesn't match an account",
    "looks like you are new to amazon",
)


def _extract_form_fields(page_html: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for tag in re.finditer(r"<input\s[^>]*>", page_html, re.IGNORECASE):
        tag_str = tag.group(0)
        name = re.search(r'name=["\']([^"\']*)["\']', tag_str)
        value = re.search(r'value=["\']([^"\']*)["\']', tag_str)
        if name and value:
            fields[name.group(1)] = value.group(1)
    return fields


def _extract_form_action(page_html: str) -> str | None:
    for form_tag in re.finditer(r"<form\s[^>]*>", page_html, re.IGNORECASE):
        tag = form_tag.group(0)
        action_match = re.search(r'action=["\']([^"\']*)["\']', tag)
        if not action_match:
            continue
        action = unescape(action_match.group(1))
        name_match = re.search(r'name=["\']([^"\']*)["\']', tag)
        if name_match and name_match.group(1) == "signIn":
            return action
        if "/ap/signin" in action or "/ax/claim" in action:
            return action
    return None


def _is_captcha(page_html: str) -> bool:
    lower = page_html.lower()
    return any(marker in lower for marker in _CAPTCHA_MARKERS)


async def validate_amazon(phone: str) -> Result:
    e164 = normalize_phone(phone)
    if not e164:
        return Result.error(f"Invalid phone number: {phone}", url=SHOW_URL)

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        async with httpx.AsyncClient(
            timeout=15.0, follow_redirects=True, headers=headers
        ) as client:
            resp = await client.get(_SIGNIN_URL)
            if resp.status_code != 200:
                return Result.error(
                    f"Failed to load sign-in page: HTTP {resp.status_code}",
                    url=SHOW_URL,
                )
            if _is_captcha(resp.text):
                return Result.error("CAPTCHA detected (IP may be flagged)", url=SHOW_URL)

            data = _extract_form_fields(resp.text)
            post_url = _extract_form_action(resp.text)
            if not data or not post_url:
                return Result.error("Could not extract sign-in form", url=SHOW_URL)
            if post_url.startswith("/"):
                post_url = "https://www.amazon.com" + post_url

            data["email"] = e164
            resp = await client.post(post_url, data=data)

            if resp.status_code == 429:
                return Result.error("Rate limited", url=SHOW_URL)
            if resp.status_code not in (200, 302):
                return Result.error(f"Unexpected HTTP {resp.status_code}", url=SHOW_URL)
            if _is_captcha(resp.text):
                return Result.error("CAPTCHA challenge returned", url=SHOW_URL)

            body = resp.text
            body_lower = body.lower()
            if any(m in body for m in _FOUND_MARKERS):
                return Result.taken(url=SHOW_URL)
            if any(m in body_lower for m in _NOT_FOUND_MARKERS):
                return Result.available(url=SHOW_URL)

            return Result.error("Unrecognized Amazon sign-in response", url=SHOW_URL)
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=SHOW_URL)
    except Exception as e:
        return Result.error(e, url=SHOW_URL)
