"""Facebook account lookup by phone number.

Uses Facebook's silent account-identification endpoint (identify.php?ctx=recover),
which reports whether a phone number matches an account before any recovery
message or OTP is sent.
"""

import re

import httpx

from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

SHOW_URL = "https://facebook.com"

_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
)


async def validate_facebook(phone: str) -> Result:
    e164 = normalize_phone(phone)
    if not e164:
        return Result.error(f"Invalid phone number: {phone}", url=SHOW_URL)

    async with httpx.AsyncClient(timeout=15.0, http2=True, follow_redirects=False) as client:
        try:
            await client.get(
                "https://m.facebook.com/login/",
                headers={
                    "User-Agent": _UA,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Encoding": "identity",
                },
            )

            res2 = await client.get(
                "https://www.facebook.com",
                params={"_rdr": ""},
                headers={
                    "User-Agent": _UA,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Encoding": "identity",
                    "accept-language": "en-US,en;q=0.9",
                    "referer": "https://www.google.com/",
                },
            )
            page_html = res2.text

            lsd_match = (
                re.search(r'\["LSD",\[\],\{"token":"([^"]+)"\}', page_html)
                or re.search(r'name="lsd"\s+value="([^"]+)"', page_html)
                or re.search(r'"lsd":"([^"]+)"', page_html)
            )
            j_match = re.search(r"jazoest=(\d+)", page_html) or re.search(
                r'name="jazoest"\s+value="(\d+)"', page_html
            )
            if not lsd_match or not j_match:
                return Result.error("Failed to extract tokens (LSD/Jazoest)", url=SHOW_URL)

            lsd = lsd_match.group(1)
            jazoest = j_match.group(1)

            response = await client.post(
                "https://www.facebook.com/ajax/login/help/identify.php",
                params={"ctx": "recover"},
                data={
                    "jazoest": jazoest,
                    "lsd": lsd,
                    "email": e164,
                    "did_submit": "1",
                    "__user": "0",
                    "__a": "1",
                    "__req": "7",
                },
                headers={
                    "User-Agent": _UA,
                    "Accept-Encoding": "identity",
                    "x-asbd-id": "359341",
                    "x-fb-lsd": lsd,
                    "origin": "https://www.facebook.com",
                    "referer": (
                        "https://www.facebook.com/login/identify/"
                        "?ctx=recover&ars=facebook_login&from_login_screen=0"
                    ),
                    "accept-language": "en-US,en;q=0.9",
                },
            )

            if response.status_code == 429:
                return Result.error("Rate limited by Facebook", url=SHOW_URL)

            body = response.text
            if '"error":3252001' in body or "temporarily blocked" in body.lower():
                return Result.error("Rate limited by Facebook (IP blocked)", url=SHOW_URL)
            if (
                "These accounts matched your search" in body
                or "redirectPageTo" in body
                or "recover/initiate" in body
            ):
                return Result.taken(url=SHOW_URL)
            if (
                "No search results" in body
                or "Your search did not return any results." in body
            ):
                return Result.available(url=SHOW_URL)

            return Result.error("Unrecognized Facebook response", url=SHOW_URL)
        except Exception as e:
            return Result.error(e, url=SHOW_URL)
