"""Whitepages exposure check (listing URL + official opt-out link only).

Never extracts listing contents and never bypasses bot challenges.
"""

from doxxx.core.phone_exposure import check_people_search_exposure
from doxxx.core.result import Result

BASE = "https://www.whitepages.com"
OPT_OUT_URL = f"{BASE}/suppression-requests"
NOT_FOUND_MARKERS = (
    "no results found",
    "we couldn't find",
    "we could not find any records",
)
FOUND_MARKERS = (
    "phone owner",
    "associated people",
    "current address",
)


def _listing_url(npa: str, nxx: str, line: str) -> str:
    return f"{BASE}/phone/1-{npa}-{nxx}-{line}"


async def validate_whitepages(phone: str) -> Result:
    return await check_people_search_exposure(
        phone,
        url_builder=_listing_url,
        opt_out_url=OPT_OUT_URL,
        not_found_markers=NOT_FOUND_MARKERS,
        found_markers=FOUND_MARKERS,
    )
