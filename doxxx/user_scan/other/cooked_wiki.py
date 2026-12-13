"""cooked.wiki username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_cooked_wiki(user):
    url = f"https://cooked.wiki/user/{user}"
    show_url = f"https://cooked.wiki/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
