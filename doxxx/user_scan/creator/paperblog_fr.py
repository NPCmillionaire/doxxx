"""paperblog.fr username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_paperblog_fr(user):
    url = f"https://www.paperblog.fr/users/{user}/"
    show_url = f"https://www.paperblog.fr/users/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
