"""Linuxfr username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_linuxfr_org(user):
    url = f"https://linuxfr.org/users/{user}"
    show_url = f"https://linuxfr.org/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
