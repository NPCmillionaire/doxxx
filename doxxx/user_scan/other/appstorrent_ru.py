"""AppsTorrent username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_appstorrent_ru(user):
    url = f"https://appstorrent.ru/user/{user}/"
    show_url = f"https://appstorrent.ru/user/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
