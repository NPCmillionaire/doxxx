"""swebbtv.se username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_swebbtv_se(user):
    url = f"https://swebbtv.se/a/{user}"
    show_url = f"https://swebbtv.se/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
