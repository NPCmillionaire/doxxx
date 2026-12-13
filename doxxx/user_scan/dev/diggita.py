"""diggita.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_diggita(user):
    url = f"https://diggita.com/api/v3/user?username={user}"
    show_url = f"https://diggita.com/u/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
