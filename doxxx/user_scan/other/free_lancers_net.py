"""Free-lancers username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_free_lancers_net(user):
    url = f"http://www.free-lancers.net/users/{user}/"
    show_url = f"http://www.free-lancers.net/users/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
