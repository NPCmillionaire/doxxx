"""www.mendrulandia.es username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_mendrulandia_es(user):
    url = f"https://www.mendrulandia.es/foro/memberlist.php?mode=viewprofile&un={user}"
    show_url = f"https://www.mendrulandia.es/foro/memberlist.php?mode=viewprofile&un={user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
