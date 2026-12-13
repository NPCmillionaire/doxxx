"""wox.cc username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_wox_cc(user):
    url = f"https://wox.cc/user/{user}"
    show_url = f"https://wox.cc/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
