"""Pronouns.page username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pronouns_page(user):
    url = f"https://pronouns.page/@{user}"
    show_url = f"https://pronouns.page/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
