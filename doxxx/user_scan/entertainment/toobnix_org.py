"""toobnix.org username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_toobnix_org(user):
    url = f"https://toobnix.org/a/{user}"
    show_url = f"https://toobnix.org/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
