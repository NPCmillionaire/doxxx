"""Radaris exposure check (listing URL + official opt-out link only).

Never extracts listing contents and never bypasses bot challenges.
"""

from doxxx.core.phone_exposure import check_people_search_exposure
from doxxx.core.result import Result

BASE = "https://radaris.com"
OPT_OUT_URL = f"{BASE}/control/privacy"
NOT_FOUND_MARKERS = (
    "no results found",
    "no records found",
    "nothing found",
)
FOUND_MARKERS = (
    "possible relatives",
    "current address",
    "phone owner",
)


def _listing_url(npa: str, nxx: str, line: str) -> str:
    return f"{BASE}/p/{npa}-{nxx}-{line}/"


async def validate_radaris(phone: str) -> Result:
    return await check_people_search_exposure(
        phone,
        url_builder=_listing_url,
        opt_out_url=OPT_OUT_URL,
        not_found_markers=NOT_FOUND_MARKERS,
        found_markers=FOUND_MARKERS,
    )
