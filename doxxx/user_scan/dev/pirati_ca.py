"""pirati.ca username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pirati_ca(user):
    url = f"https://pirati.ca/profile/{user}"
    show_url = f"https://pirati.ca/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
