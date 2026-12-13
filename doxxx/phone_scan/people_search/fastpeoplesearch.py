"""FastPeopleSearch exposure check (listing URL + official opt-out link only).

Never extracts listing contents and never bypasses bot challenges.
"""

from doxxx.core.phone_exposure import check_people_search_exposure
from doxxx.core.result import Result

BASE = "https://www.fastpeoplesearch.com"
OPT_OUT_URL = f"{BASE}/removal"
NOT_FOUND_MARKERS = (
    "we could not find any results",
    "no results found",
    "we didn't find any results",
)
# Not "current address": every page's meta description says "get the owners
# current address, phone, email, relatives", listed or not.
FOUND_MARKERS = (
    "possible relatives",
    "also known as",
)


def _listing_url(npa: str, nxx: str, line: str) -> str:
    return f"{BASE}/{npa}-{nxx}-{line}"


async def validate_fastpeoplesearch(phone: str) -> Result:
    return await check_people_search_exposure(
        phone,
        url_builder=_listing_url,
        opt_out_url=OPT_OUT_URL,
        not_found_markers=NOT_FOUND_MARKERS,
        found_markers=FOUND_MARKERS,
    )
