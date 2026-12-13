"""pagan.plus username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pagan_plus(user):
    url = f"https://pagan.plus/@{user}"
    show_url = f"https://pagan.plus/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
