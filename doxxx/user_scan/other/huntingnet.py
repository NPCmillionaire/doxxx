"""Huntingnet username check (message verified)."""

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

PRESENCE_MARKERS = (
    'profilefield_category',
    'profilefield_list',
)
ABSENCE_MARKERS = (
    'This user has not registered and therefore does not have a profile to view.',
)


def validate_huntingnet(user):
    url = f"https://www.huntingnet.com/forum/members/{user}.html"
    show_url = f"https://www.huntingnet.com/forum/members/{user}.html"

    def process(response):
        text = response.text
        if response.status_code == 200 and any(m in text for m in PRESENCE_MARKERS):
            return Result.taken()
        if response.status_code in (404, 410) or any(m in text for m in ABSENCE_MARKERS):
            return Result.available()
        return Result.error(f"Unexpected response (HTTP {response.status_code})")

    return generic_validate(url, process, show_url=show_url)
