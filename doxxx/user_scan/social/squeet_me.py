"""squeet.me username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_squeet_me(user):
    url = f"https://squeet.me/profile/{user}"
    show_url = f"https://squeet.me/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
