"""anvil.works username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_anvil_works(user):
    url = f"https://anvil.works/forum/u/{user}"
    show_url = f"https://anvil.works/forum/u/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
