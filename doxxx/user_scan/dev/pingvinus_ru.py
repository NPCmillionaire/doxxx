"""pingvinus.ru username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pingvinus_ru(user):
    url = f"https://pingvinus.ru/user/{user}"
    show_url = f"https://pingvinus.ru/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
