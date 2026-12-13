"""Namuwiki username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_namu_wiki(user):
    url = f"https://namu.wiki/w/%EC%82%AC%EC%9A%A9%EC%9E%90:{user}"
    show_url = f"https://namu.wiki/w/%EC%82%AC%EC%9A%A9%EC%9E%90:{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
