"""Masterkrasok username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_masterkrasok_ru(user):
    url = f"https://masterkrasok.ru/{user}"
    show_url = f"https://masterkrasok.ru/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
