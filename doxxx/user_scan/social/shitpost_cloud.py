"""shitpost.cloud username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_shitpost_cloud(user):
    url = f"https://shitpost.cloud/.well-known/webfinger?resource=acct:{user}@shitpost.cloud"
    show_url = f"https://shitpost.cloud/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
