"""Writercenter username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_writercenter_ru(user):
    url = f"https://writercenter.ru/profile/{user}/"
    show_url = f"https://writercenter.ru/profile/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
