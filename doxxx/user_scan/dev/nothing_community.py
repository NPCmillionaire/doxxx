"""Nothing Community username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_nothing_community(user):
    url = f"https://nothing.community/u/{user}"
    show_url = f"https://nothing.community/u/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
