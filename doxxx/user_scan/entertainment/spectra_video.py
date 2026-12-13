"""spectra.video username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_spectra_video(user):
    url = f"https://spectra.video/a/{user}"
    show_url = f"https://spectra.video/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
