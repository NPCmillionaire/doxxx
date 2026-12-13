"""devs.live username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_devs_live(user):
    url = f"https://devs.live/.well-known/webfinger?resource=acct:{user}@devs.live"
    show_url = f"https://devs.live/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
