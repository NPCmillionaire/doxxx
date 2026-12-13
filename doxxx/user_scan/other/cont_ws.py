"""Cont username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_cont_ws(user):
    url = f"https://cont.ws/@{user}"
    show_url = f"https://cont.ws/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
