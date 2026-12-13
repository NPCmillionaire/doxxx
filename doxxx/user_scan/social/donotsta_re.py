"""donotsta.re username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_donotsta_re(user):
    url = f"https://donotsta.re/.well-known/webfinger?resource=acct:{user}@donotsta.re"
    show_url = f"https://donotsta.re/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
