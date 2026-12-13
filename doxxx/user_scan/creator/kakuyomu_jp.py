"""Kakuyomu username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_kakuyomu_jp(user):
    url = f"https://kakuyomu.jp/users/{user}"
    show_url = f"https://kakuyomu.jp/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
