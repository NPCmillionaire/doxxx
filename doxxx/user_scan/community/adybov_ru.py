"""adybov.ru/forum username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_adybov_ru(user):
    url = f"https://adybov.ru/forum/memberlist.php?mode=viewprofile&un={user}"
    show_url = f"https://adybov.ru/forum/memberlist.php?mode=viewprofile&un={user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
