"""profi.ru username check (message verified)."""

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

PRESENCE_MARKERS = (
    'PROFILE',
    'profiles',
    'profileOIO',
    'fullProfile',
    'profileUGC2',
)
ABSENCE_MARKERS = (
    'page-404__paragraph',
)


def validate_profi_ru(user):
    url = f"https://profi.ru/profile/{user}/"
    show_url = f"https://profi.ru/profile/{user}/"

    def process(response):
        text = response.text
        if response.status_code == 200 and any(m in text for m in PRESENCE_MARKERS):
            return Result.taken()
        if response.status_code in (404, 410) or any(m in text for m in ABSENCE_MARKERS):
            return Result.available()
        return Result.error(f"Unexpected response (HTTP {response.status_code})")

    return generic_validate(url, process, show_url=show_url)
