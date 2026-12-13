"""fediverse.tv username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_fediverse_tv(user):
    url = f"https://fediverse.tv/a/{user}"
    show_url = f"https://fediverse.tv/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
