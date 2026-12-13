"""Vjudge username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_vjudge_net(user):
    url = f"https://VJudge.net/user/{user}"
    show_url = f"https://VJudge.net/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
