"""dt125r.co.uk username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_dt125r_co_uk(user):
    url = f"https://dt125r.co.uk/user/{user}"
    show_url = f"https://dt125r.co.uk/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
