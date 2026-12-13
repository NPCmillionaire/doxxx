"""bonfire.cafe username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_bonfire_cafe(user):
    url = f"https://bonfire.cafe/.well-known/webfinger?resource=acct:{user}@bonfire.cafe"
    show_url = f"https://bonfire.cafe/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
