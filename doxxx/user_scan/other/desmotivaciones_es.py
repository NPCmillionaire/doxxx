"""desmotivaciones.es username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_desmotivaciones_es(user):
    url = f"https://desmotivaciones.es/u/{user}"
    show_url = f"https://desmotivaciones.es/u/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
