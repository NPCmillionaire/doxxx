"""Listed.to username check (message verified)."""

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

PRESENCE_MARKERS = (
    '<div class="header-image-container"><p class="header-author-capital">L</p></div>',
)
ABSENCE_MARKERS = (
    '<h3 class="h3">Featured authors</h3>',
)


def validate_listed_to(user):
    url = f"https://listed.to/@{user}"
    show_url = f"https://listed.to/@{user}"

    def process(response):
        text = response.text
        if response.status_code == 200 and any(m in text for m in PRESENCE_MARKERS):
            return Result.taken()
        if response.status_code in (404, 410) or any(m in text for m in ABSENCE_MARKERS):
            return Result.available()
        return Result.error(f"Unexpected response (HTTP {response.status_code})")

    return generic_validate(url, process, show_url=show_url)
