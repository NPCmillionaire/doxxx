"""RcloneForum username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_forum_rclone_org(user):
    url = f"https://forum.rclone.org/u/{user}"
    show_url = f"https://forum.rclone.org/u/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
