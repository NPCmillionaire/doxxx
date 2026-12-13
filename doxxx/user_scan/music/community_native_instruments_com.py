"""NICommunityForum username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_community_native_instruments_com(user):
    url = f"https://community.native-instruments.com/profile/{user}"
    show_url = f"https://community.native-instruments.com/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
