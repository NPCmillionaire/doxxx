"""makertube.net username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_makertube_net(user):
    url = f"https://makertube.net/a/{user}"
    show_url = f"https://makertube.net/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
