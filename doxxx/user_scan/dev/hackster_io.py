"""Hackster username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_hackster_io(user):
    url = f"https://www.hackster.io/{user}"
    show_url = f"https://www.hackster.io/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
