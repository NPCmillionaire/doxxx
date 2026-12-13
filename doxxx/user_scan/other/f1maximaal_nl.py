"""F1Maximaal username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_f1maximaal_nl(user):
    url = f"https://www.f1maximaal.nl/user/{user}"
    show_url = f"https://www.f1maximaal.nl/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
