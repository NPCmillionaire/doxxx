"""peertube.stream username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_peertube_stream(user):
    url = f"https://peertube.stream/a/{user}"
    show_url = f"https://peertube.stream/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
