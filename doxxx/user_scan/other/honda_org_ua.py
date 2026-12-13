"""Honda username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_honda_org_ua(user):
    url = f"https://honda.org.ua/forum/user/{user}"
    show_url = f"https://honda.org.ua/forum/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
