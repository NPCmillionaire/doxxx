"""dflund.se username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_dflund_se(user):
    url = f"https://dflund.se/~{user}/"
    show_url = f"https://dflund.se/~{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
