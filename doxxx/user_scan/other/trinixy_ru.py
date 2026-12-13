"""Trinixy username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_trinixy_ru(user):
    url = f"https://trinixy.ru/user/{user}/"
    show_url = f"https://trinixy.ru/user/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
