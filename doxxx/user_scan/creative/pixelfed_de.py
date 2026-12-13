"""pixelfed.de username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pixelfed_de(user):
    url = f"https://pixelfed.de/{user}"
    show_url = f"https://pixelfed.de/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
