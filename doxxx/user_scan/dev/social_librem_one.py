"""SocialLibremOne username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_social_librem_one(user):
    url = f"https://social.librem.one/@{user}"
    show_url = f"https://social.librem.one/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
