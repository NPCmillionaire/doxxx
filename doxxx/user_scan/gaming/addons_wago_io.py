"""Addons.wago username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_addons_wago_io(user):
    url = f"https://addons.wago.io/user/{user}"
    show_url = f"https://addons.wago.io/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
