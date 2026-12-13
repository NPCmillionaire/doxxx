"""instantcms.ru username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_instantcms_ru(user):
    url = f"https://instantcms.ru/users/{user}"
    show_url = f"https://instantcms.ru/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
