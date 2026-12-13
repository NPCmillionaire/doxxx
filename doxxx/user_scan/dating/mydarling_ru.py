"""Mydarling username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_mydarling_ru(user):
    url = f"http://mydarling.ru/page/{user}/frl-4"
    show_url = f"http://mydarling.ru/page/{user}/frl-4"

    return status_validate(url, [404, 410], 200, show_url=show_url)
