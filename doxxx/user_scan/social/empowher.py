"""Empowher username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_empowher(user):
    url = f"https://www.empowher.com/users/{user}"
    show_url = f"https://www.empowher.com/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
