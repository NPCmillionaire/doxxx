"""LOR username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_linux_org_ru(user):
    url = f"https://www.linux.org.ru/people/{user}/profile"
    show_url = f"https://www.linux.org.ru/people/{user}/profile"

    return status_validate(url, [404, 410], 200, show_url=show_url)
