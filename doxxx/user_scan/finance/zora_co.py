"""Zora username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_zora_co(user):
    url = f"https://zora.co/@{user}"
    show_url = f"https://zora.co/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
