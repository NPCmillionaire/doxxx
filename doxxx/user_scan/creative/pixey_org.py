"""pixey.org username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pixey_org(user):
    url = f"https://pixey.org/{user}"
    show_url = f"https://pixey.org/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
