"""fusionauth.io/community/forum username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_fusionauth_io(user):
    url = f"https://fusionauth.io/community/forum/user/{user}"
    show_url = f"https://fusionauth.io/community/forum/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
