"""paperjale.eus username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_paperjale_eus(user):
    url = f"https://paperjale.eus/user/{user}"
    show_url = f"https://paperjale.eus/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
