"""Mail.ru mailbox existence check via the public account availability API.

Applies to Mail.ru-hosted domains (mail.ru, bk.ru, inbox.ru, list.ru,
internet.ru, xmail.ru, mail.ua). Passive — sends nothing to the mailbox.
"""

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.result import Result

SHOW_URL = "https://mail.ru"
API_URL = "https://account.mail.ru/api/v1/user/exists"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}
MAILRU_DOMAINS = frozenset(
    {"mail.ru", "bk.ru", "inbox.ru", "list.ru", "internet.ru", "xmail.ru", "mail.ua"}
)


async def validate_mailru(email: str) -> Result:
    """Check whether a Mail.ru-domain mailbox is registered."""
    email_clean = email.strip().lower()
    _, _, domain = email_clean.rpartition("@")
    if domain not in MAILRU_DOMAINS:
        return Result.available(url=SHOW_URL)

    timeout = get_global_timeout() or DEFAULT_TIMEOUT
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(API_URL, params={"email": email_clean}, headers=HEADERS)
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=SHOW_URL)
    except httpx.HTTPError as e:
        return Result.error(e, url=SHOW_URL)

    if response.status_code == 429:
        return Result.error("Rate limited", url=SHOW_URL)
    if response.status_code != 200:
        return Result.error(f"Unexpected HTTP {response.status_code}", url=SHOW_URL)

    try:
        data = response.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response", url=SHOW_URL)

    body = data.get("body") if isinstance(data, dict) else None
    if not isinstance(body, dict) or not isinstance(body.get("exists"), bool):
        return Result.error("Unexpected response format", url=SHOW_URL)

    if body["exists"]:
        return Result.taken(url=SHOW_URL, extra={"domain": domain})
    return Result.available(url=SHOW_URL)
