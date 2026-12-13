"""Velog username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_velog_io(user):
    url = f"https://velog.io/@{user}/posts"
    show_url = f"https://velog.io/@{user}/posts"

    return status_validate(url, [404, 410], 200, show_url=show_url)
