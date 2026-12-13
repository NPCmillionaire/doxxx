"""peertube.wtf username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_peertube_wtf(user):
    url = f"https://peertube.wtf/a/{user}"
    show_url = f"https://peertube.wtf/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
