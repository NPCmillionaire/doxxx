"""pkgbuild.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_pkgbuild(user):
    url = f"https://pkgbuild.com/~{user}/"
    show_url = f"https://pkgbuild.com/~{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
