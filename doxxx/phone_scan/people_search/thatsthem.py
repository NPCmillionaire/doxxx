"""ThatsThem exposure check (listing URL + official opt-out link only).

Never extracts listing contents and never bypasses bot challenges.
"""

from doxxx.core.phone_exposure import check_people_search_exposure
from doxxx.core.result import Result

BASE = "https://thatsthem.com"
OPT_OUT_URL = f"{BASE}/optout"
NOT_FOUND_MARKERS = (
    "no records found",
    "we couldn't find",
    "no results found",
)
FOUND_MARKERS = (
    "current address",
    "phone number owner",
    "also known as",
)


def _listing_url(npa: str, nxx: str, line: str) -> str:
    return f"{BASE}/phone/{npa}-{nxx}-{line}"


async def validate_thatsthem(phone: str) -> Result:
    return await check_people_search_exposure(
        phone,
        url_builder=_listing_url,
        opt_out_url=OPT_OUT_URL,
        not_found_markers=NOT_FOUND_MARKERS,
        found_markers=FOUND_MARKERS,
    )
