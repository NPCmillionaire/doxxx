"""N4g username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_n4g(user):
    url = f"https://n4g.com/user/home/{user}"
    show_url = f"https://n4g.com/user/home/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
