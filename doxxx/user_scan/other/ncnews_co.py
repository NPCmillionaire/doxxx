"""ncnews.co username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_ncnews_co(user):
    url = f"https://ncnews.co/profile/{user}"
    show_url = f"https://ncnews.co/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
