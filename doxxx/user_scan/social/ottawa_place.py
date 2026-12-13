"""ottawa.place username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_ottawa_place(user):
    url = f"https://ottawa.place/@{user}"
    show_url = f"https://ottawa.place/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
