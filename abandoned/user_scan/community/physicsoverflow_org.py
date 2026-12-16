"""physicsoverflow.org username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_physicsoverflow_org(user):
    url = f"https://physicsoverflow.org/user/{user}"
    show_url = f"https://physicsoverflow.org/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
