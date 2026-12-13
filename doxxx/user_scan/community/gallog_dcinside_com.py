"""Dcinside username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_gallog_dcinside_com(user):
    url = f"https://gallog.dcinside.com/{user}"
    show_url = f"https://gallog.dcinside.com/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
