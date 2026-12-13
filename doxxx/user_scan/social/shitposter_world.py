"""shitposter.world username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_shitposter_world(user):
    url = f"https://shitposter.world/.well-known/webfinger?resource=acct:{user}@shitposter.world"
    show_url = f"https://shitposter.world/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
