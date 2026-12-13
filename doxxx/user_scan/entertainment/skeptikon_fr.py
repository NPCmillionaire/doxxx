"""skeptikon.fr username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_skeptikon_fr(user):
    url = f"https://skeptikon.fr/a/{user}"
    show_url = f"https://skeptikon.fr/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
