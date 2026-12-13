"""Nixp username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_nixp_ru(user):
    url = f"https://www.nixp.ru/user/{user}"
    show_url = f"https://www.nixp.ru/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
