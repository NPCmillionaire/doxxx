"""USPhoneBook exposure check (listing URL + official opt-out link only).

Never extracts listing contents and never bypasses bot challenges.
"""

from doxxx.core.phone_exposure import check_people_search_exposure
from doxxx.core.result import Result

BASE = "https://www.usphonebook.com"
OPT_OUT_URL = f"{BASE}/opt-out"
NOT_FOUND_MARKERS = (
    "no results found",
    "we could not find any results",
    "we didn't find any results",
)
FOUND_MARKERS = (
    "current address",
    "possible relatives",
    "phone owner",
)


def _listing_url(npa: str, nxx: str, line: str) -> str:
    return f"{BASE}/{npa}-{nxx}-{line}"


async def validate_usphonebook(phone: str) -> Result:
    return await check_people_search_exposure(
        phone,
        url_builder=_listing_url,
        opt_out_url=OPT_OUT_URL,
        not_found_markers=NOT_FOUND_MARKERS,
        found_markers=FOUND_MARKERS,
    )
