"""nixnet.social username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_nixnet_social(user):
    url = f"https://nixnet.social/.well-known/webfinger?resource=acct:{user}@nixnet.social"
    show_url = f"https://nixnet.social/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
