"""Psyera username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_psyera_ru(user):
    url = f"https://psyera.ru/user/{user}"
    show_url = f"https://psyera.ru/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
