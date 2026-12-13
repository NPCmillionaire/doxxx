"""linuxfoundation username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_forum_linuxfoundation_org(user):
    url = f"https://forum.linuxfoundation.org/profile/{user}"
    show_url = f"https://forum.linuxfoundation.org/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
