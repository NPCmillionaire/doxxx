"""Thebigboss username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_thebigboss_org(user):
    url = f"http://thebigboss.org/author/{user}"
    show_url = f"http://thebigboss.org/author/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
