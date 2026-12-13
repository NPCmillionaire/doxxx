"""usamimi.info username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_usamimi_info(user):
    url = f"https://usamimi.info/~{user}/"
    show_url = f"https://usamimi.info/~{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
