"""kolektiva.media username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_kolektiva_media(user):
    url = f"https://kolektiva.media/a/{user}"
    show_url = f"https://kolektiva.media/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
