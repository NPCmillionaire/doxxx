"""eBaumsWorld username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_ebaumsworld(user):
    url = f"https://www.ebaumsworld.com/user/profile/{user}"
    show_url = f"https://www.ebaumsworld.com/user/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
