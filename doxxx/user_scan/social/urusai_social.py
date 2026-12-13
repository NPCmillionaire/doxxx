"""urusai.social username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_urusai_social(user):
    url = f"https://urusai.social/.well-known/webfinger?resource=acct:{user}@urusai.social"
    show_url = f"https://urusai.social/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
