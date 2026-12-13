"""theyeshivaworld.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_theyeshivaworld(user):
    url = f"https://www.theyeshivaworld.com/coffeeroom/users/{user}"
    show_url = f"https://www.theyeshivaworld.com/coffeeroom/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
