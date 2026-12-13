"""MuffinGroup username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_forum_muffingroup_com(user):
    url = f"https://forum.muffingroup.com/betheme/profile/{user}"
    show_url = f"https://forum.muffingroup.com/betheme/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
