"""author.today username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_author_today(user):
    url = f"https://author.today/u/{user}"
    show_url = f"https://author.today/u/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
