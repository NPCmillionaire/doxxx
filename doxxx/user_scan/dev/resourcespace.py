"""resourcespace.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_resourcespace(user):
    url = f"https://www.resourcespace.com/knowledge-base/user/{user}"
    show_url = f"https://www.resourcespace.com/knowledge-base/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
