"""massagerepublic.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_massagerepublic(user):
    url = f"https://massagerepublic.com/u/{user}"
    show_url = f"https://massagerepublic.com/u/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
