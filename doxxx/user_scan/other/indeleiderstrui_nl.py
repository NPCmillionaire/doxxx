"""InDeLeiderstrui username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_indeleiderstrui_nl(user):
    url = f"https://www.indeleiderstrui.nl/user/{user}"
    show_url = f"https://www.indeleiderstrui.nl/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
