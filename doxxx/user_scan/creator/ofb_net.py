"""ofb.net username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_ofb_net(user):
    url = f"https://ofb.net/~{user}/"
    show_url = f"https://ofb.net/~{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
