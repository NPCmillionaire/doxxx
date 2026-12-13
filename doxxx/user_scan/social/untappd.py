"""Untappd username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_untappd(user):
    url = f"https://untappd.com/user/{user}"
    show_url = f"https://untappd.com/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
