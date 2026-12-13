"""Free-lance.ua username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_free_lance_ua(user):
    url = f"https://free-lance.ua/users/{user}/"
    show_url = f"https://free-lance.ua/users/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
