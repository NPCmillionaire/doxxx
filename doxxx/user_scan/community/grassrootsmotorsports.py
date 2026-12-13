"""grassrootsmotorsports.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_grassrootsmotorsports(user):
    url = f"https://grassrootsmotorsports.com/members/{user}/"
    show_url = f"https://grassrootsmotorsports.com/members/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
