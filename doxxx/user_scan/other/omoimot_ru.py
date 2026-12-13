"""Omoimot username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_omoimot_ru(user):
    url = f"https://omoimot.ru/users/{user}"
    show_url = f"https://omoimot.ru/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
