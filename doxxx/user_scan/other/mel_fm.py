"""mel.fm username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_mel_fm(user):
    url = f"https://mel.fm/blog/{user}"
    show_url = f"https://mel.fm/blog/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
