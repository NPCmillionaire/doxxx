"""kvraudio.com/forum username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_kvraudio(user):
    url = f"https://www.kvraudio.com/forum/memberlist.php?mode=viewprofile&un={user}"
    show_url = f"https://www.kvraudio.com/forum/memberlist.php?mode=viewprofile&un={user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
