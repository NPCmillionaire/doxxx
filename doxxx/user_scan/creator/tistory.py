"""Tistory username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_tistory(user):
    url = f"https://{user}.tistory.com/"
    show_url = f"https://{user}.tistory.com/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
