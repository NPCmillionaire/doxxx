"""Trisquel username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_trisquel_info(user):
    url = f"https://trisquel.info/it/users/{user}"
    show_url = f"https://trisquel.info/it/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
