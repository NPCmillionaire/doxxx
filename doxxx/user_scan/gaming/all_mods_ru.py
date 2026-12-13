"""All-mods username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_all_mods_ru(user):
    url = f"https://all-mods.ru/author/{user}/"
    show_url = f"https://all-mods.ru/author/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
