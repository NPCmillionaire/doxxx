"""Coddy username check (message verified)."""

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

PRESENCE_MARKERS = (
    'displayName',
    'og:title',
    'Private',
    'twitter:title',
)
ABSENCE_MARKERS = (
    '404 - Page not found',
)


def validate_coddy_tech(user):
    url = f"https://coddy.tech/user/{user}"
    show_url = f"https://coddy.tech/user/{user}"

    def process(response):
        text = response.text
        if response.status_code == 200 and any(m in text for m in PRESENCE_MARKERS):
            return Result.taken()
        if response.status_code in (404, 410) or any(m in text for m in ABSENCE_MARKERS):
            return Result.available()
        return Result.error(f"Unexpected response (HTTP {response.status_code})")

    return generic_validate(url, process, show_url=show_url)
