"""fotofed.nl username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_fotofed_nl(user):
    url = f"https://fotofed.nl/{user}"
    show_url = f"https://fotofed.nl/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
