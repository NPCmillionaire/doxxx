"""outerheaven.club username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_outerheaven_club(user):
    url = f"https://outerheaven.club/.well-known/webfinger?resource=acct:{user}@outerheaven.club"
    show_url = f"https://outerheaven.club/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
