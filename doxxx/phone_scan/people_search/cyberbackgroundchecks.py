"""CyberBackgroundChecks exposure check.

Reports only where a reverse-phone listing would live and how to request
removal. It never extracts listing contents (names, addresses, relatives, ages)
and does not bypass bot challenges.
"""

from doxxx.core.phone_exposure import check_people_search_exposure
from doxxx.core.result import Result

BASE = "https://www.cyberbackgroundchecks.com"
OPT_OUT_URL = f"{BASE}/removal"
NOT_FOUND_MARKERS = ("no results found", "we could not find any results")
FOUND_MARKERS = (
    "current address",
    "possible relatives",
    "also known as",
)


def _listing_url(npa: str, nxx: str, line: str) -> str:
    return f"{BASE}/phone/{npa}-{nxx}-{line}"


async def validate_cyberbackgroundchecks(phone: str) -> Result:
    return await check_people_search_exposure(
        phone,
        url_builder=_listing_url,
        opt_out_url=OPT_OUT_URL,
        not_found_markers=NOT_FOUND_MARKERS,
        found_markers=FOUND_MARKERS,
    )
