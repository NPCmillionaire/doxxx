"""Trawelling username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_traewelling_de(user):
    url = f"https://traewelling.de/@{user}"
    show_url = f"https://traewelling.de/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
