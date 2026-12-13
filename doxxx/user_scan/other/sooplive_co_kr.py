"""Soop username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_sooplive_co_kr(user):
    url = f"https://api-channel.sooplive.co.kr/v1.1/channel/{user}/station"
    show_url = f"https://www.sooplive.co.kr/station/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
