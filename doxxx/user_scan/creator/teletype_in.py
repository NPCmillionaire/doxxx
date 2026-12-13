"""Teletype username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_teletype_in(user):
    url = f"https://teletype.in/@{user}"
    show_url = f"https://teletype.in/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
