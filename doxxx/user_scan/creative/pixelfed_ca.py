"""pixelfed.ca username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pixelfed_ca(user):
    url = f"https://pixelfed.ca/{user}"
    show_url = f"https://pixelfed.ca/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
