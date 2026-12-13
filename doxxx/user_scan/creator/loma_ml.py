"""loma.ml username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_loma_ml(user):
    url = f"https://loma.ml/profile/{user}"
    show_url = f"https://loma.ml/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
