"""mover.uz username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_mover_uz(user):
    url = f"https://mover.uz/channel/{user}"
    show_url = f"https://mover.uz/channel/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
