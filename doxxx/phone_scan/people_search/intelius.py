"""Intelius exposure check (listing URL + official opt-out link only).

Never extracts listing contents and never bypasses bot challenges.
"""

from doxxx.core.phone_exposure import check_people_search_exposure
from doxxx.core.result import Result

BASE = "https://www.intelius.com"
OPT_OUT_URL = "https://suppression.peopleconnect.us/login"
NOT_FOUND_MARKERS = (
    "no results found",
    "we couldn't find",
    "no records found",
)
FOUND_MARKERS = (
    "possible relatives",
    "associated names",
    "phone owner",
)


def _listing_url(npa: str, nxx: str, line: str) -> str:
    return f"{BASE}/reverse-phone-lookup/{npa}-{nxx}-{line}/"


async def validate_intelius(phone: str) -> Result:
    return await check_people_search_exposure(
        phone,
        url_builder=_listing_url,
        opt_out_url=OPT_OUT_URL,
        not_found_markers=NOT_FOUND_MARKERS,
        found_markers=FOUND_MARKERS,
    )
