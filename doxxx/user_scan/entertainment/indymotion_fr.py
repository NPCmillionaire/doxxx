"""indymotion.fr username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_indymotion_fr(user):
    url = f"https://indymotion.fr/a/{user}"
    show_url = f"https://indymotion.fr/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
