"""PromoDJ username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_promodj(user):
    url = f"https://promodj.com/{user}"
    show_url = f"https://promodj.com/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
