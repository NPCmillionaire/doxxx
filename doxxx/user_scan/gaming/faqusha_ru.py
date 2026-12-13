"""Faqusha username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_faqusha_ru(user):
    url = f"https://faqusha.ru/profile/{user}/"
    show_url = f"https://faqusha.ru/profile/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
