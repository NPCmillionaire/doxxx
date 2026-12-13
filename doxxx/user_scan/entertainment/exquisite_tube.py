"""exquisite.tube username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_exquisite_tube(user):
    url = f"https://exquisite.tube/a/{user}"
    show_url = f"https://exquisite.tube/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
