"""tankie.tube username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_tankie_tube(user):
    url = f"https://tankie.tube/a/{user}"
    show_url = f"https://tankie.tube/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
