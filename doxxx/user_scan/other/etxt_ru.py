"""Etxt username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_etxt_ru(user):
    url = f"https://www.etxt.ru/{user}.html"
    show_url = f"https://www.etxt.ru/{user}.html"

    return status_validate(url, [404, 410], 200, show_url=show_url)
