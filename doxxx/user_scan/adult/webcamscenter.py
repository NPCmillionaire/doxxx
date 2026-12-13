"""webcamscenter.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_webcamscenter(user):
    url = f"https://webcamscenter.com/user/{user}"
    show_url = f"https://webcamscenter.com/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
