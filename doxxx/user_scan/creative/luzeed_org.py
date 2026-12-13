"""luzeed.org username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_luzeed_org(user):
    url = f"https://luzeed.org/{user}"
    show_url = f"https://luzeed.org/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
