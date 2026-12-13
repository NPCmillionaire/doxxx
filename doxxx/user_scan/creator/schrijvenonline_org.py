"""SchrijvenOnline username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_schrijvenonline_org(user):
    url = f"https://schrijvenonline.org/gebruiker/{user}"
    show_url = f"https://schrijvenonline.org/gebruiker/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
