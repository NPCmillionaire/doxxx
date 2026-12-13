"""fgc.network username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_fgc_network(user):
    url = f"https://fgc.network/.well-known/webfinger?resource=acct:{user}@fgc.network"
    show_url = f"https://fgc.network/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
