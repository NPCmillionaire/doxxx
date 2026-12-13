"""mstdn.science username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_mstdn_science(user):
    url = f"https://mstdn.science/@{user}"
    show_url = f"https://mstdn.science/@{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
