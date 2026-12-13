"""lada-largus.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_lada_largus(user):
    url = f"http://www.lada-largus.com/users/{user}"
    show_url = f"http://www.lada-largus.com/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
