"""computerfairi.es username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_computerfairi_es(user):
    url = f"https://computerfairi.es/@{user}"
    show_url = f"https://computerfairi.es/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
