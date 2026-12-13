"""c3.hu username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_c3_hu(user):
    url = f"https://www.c3.hu/~{user}/"
    show_url = f"https://www.c3.hu/~{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
