"""PokeFarm username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pokefarm(user):
    url = f"https://pokefarm.com/user/{user}"
    show_url = f"https://pokefarm.com/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
