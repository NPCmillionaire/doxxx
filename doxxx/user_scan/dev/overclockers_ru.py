"""Overclockers username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_overclockers_ru(user):
    url = f"https://overclockers.ru/cpubase/user/{user}"
    show_url = f"https://overclockers.ru/cpubase/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
