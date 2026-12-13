"""line.me username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_line_me(user):
    url = f"https://line.me/R/ti/p/@{user}?from=page"
    show_url = f"https://line.me/R/ti/p/@{user}?from=page"

    return status_validate(url, [404, 410], 200, show_url=show_url)
