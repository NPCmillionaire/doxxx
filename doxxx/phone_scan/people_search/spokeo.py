"""Spokeo exposure check (listing URL + official opt-out link only).

Never extracts listing contents and never bypasses bot challenges.
"""

from doxxx.core.phone_exposure import check_people_search_exposure
from doxxx.core.result import Result

BASE = "https://www.spokeo.com"
OPT_OUT_URL = f"{BASE}/optout"
NOT_FOUND_MARKERS = (
    "we didn't find any results",
    "no results found",
    "sorry, we couldn't find",
    "did not match any results",
)
FOUND_MARKERS = (
    "possible owner",
    "associated names",
    "possible relatives",
)


def _listing_url(npa: str, nxx: str, line: str) -> str:
    return f"{BASE}/{npa}-{nxx}-{line}"


async def validate_spokeo(phone: str) -> Result:
    return await check_people_search_exposure(
        phone,
        url_builder=_listing_url,
        opt_out_url=OPT_OUT_URL,
        not_found_markers=NOT_FOUND_MARKERS,
        found_markers=FOUND_MARKERS,
    )
