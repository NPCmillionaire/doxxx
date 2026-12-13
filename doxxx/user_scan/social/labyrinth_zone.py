"""labyrinth.zone username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_labyrinth_zone(user):
    url = f"https://labyrinth.zone/.well-known/webfinger?resource=acct:{user}@labyrinth.zone"
    show_url = f"https://labyrinth.zone/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
