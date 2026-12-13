"""Modx_pro username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_modx_pro(user):
    url = f"https://modx.pro/users/{user}"
    show_url = f"https://modx.pro/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
