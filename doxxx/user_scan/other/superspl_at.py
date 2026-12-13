"""superspl.at username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_superspl_at(user):
    url = f"https://superspl.at/user/{user}"
    show_url = f"https://superspl.at/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
