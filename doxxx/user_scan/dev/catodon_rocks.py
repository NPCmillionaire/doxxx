"""catodon.rocks username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_catodon_rocks(user):
    url = f"https://catodon.rocks/.well-known/webfinger?resource=acct:{user}@catodon.rocks"
    show_url = f"https://catodon.rocks/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
