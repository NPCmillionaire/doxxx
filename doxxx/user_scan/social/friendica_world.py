"""friendica.world username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_friendica_world(user):
    url = f"https://friendica.world/profile/{user}"
    show_url = f"https://friendica.world/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
