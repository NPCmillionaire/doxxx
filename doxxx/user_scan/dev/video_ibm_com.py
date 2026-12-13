"""IBM Video username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_video_ibm_com(user):
    url = f"https://video.ibm.com/{user}"
    show_url = f"https://video.ibm.com/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
