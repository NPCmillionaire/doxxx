"""Gingerbread username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_gingerbread_org_uk(user):
    url = f"https://www.gingerbread.org.uk/members/{user}/"
    show_url = f"https://www.gingerbread.org.uk/members/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
