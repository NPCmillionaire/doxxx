"""AudioZ username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_audioz_download(user):
    url = f"https://audioz.download/user/{user}/"
    show_url = f"https://audioz.download/user/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
