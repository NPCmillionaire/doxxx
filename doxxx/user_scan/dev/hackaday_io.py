"""Hackaday username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_hackaday_io(user):
    url = f"https://hackaday.io/{user}"
    show_url = f"https://hackaday.io/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
