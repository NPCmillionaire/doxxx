"""shaiba.kz username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_shaiba_kz(user):
    url = f"https://shaiba.kz/user/profile/{user}"
    show_url = f"https://shaiba.kz/user/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
