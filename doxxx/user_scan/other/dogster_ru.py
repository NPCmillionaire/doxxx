"""Dogster username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_dogster_ru(user):
    url = f"http://dogster.ru/users/{user}/"
    show_url = f"http://dogster.ru/users/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
