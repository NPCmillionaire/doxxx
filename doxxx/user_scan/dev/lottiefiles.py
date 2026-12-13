"""Lottiefiles username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_lottiefiles(user):
    url = f"https://lottiefiles.com/{user}"
    show_url = f"https://lottiefiles.com/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
