"""stereophonic.space username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_stereophonic_space(user):
    url = f"https://stereophonic.space/.well-known/webfinger?resource=acct:{user}@stereophonic.space"
    show_url = f"https://stereophonic.space/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
