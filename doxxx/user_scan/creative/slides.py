"""Slides username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_slides(user):
    url = f"https://slides.com/{user}"
    show_url = f"https://slides.com/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
