"""VLR username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_vlr_gg(user):
    url = f"https://www.vlr.gg/user/{user}"
    show_url = f"https://www.vlr.gg/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
