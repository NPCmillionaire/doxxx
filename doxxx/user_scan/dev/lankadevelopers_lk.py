"""lankadevelopers.lk username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_lankadevelopers_lk(user):
    url = f"https://lankadevelopers.lk/user/{user}"
    show_url = f"https://lankadevelopers.lk/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
