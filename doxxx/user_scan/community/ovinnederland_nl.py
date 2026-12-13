"""ovinnederland.nl username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_ovinnederland_nl(user):
    url = f"https://ovinnederland.nl/memberlist.php?mode=viewprofile&un={user}"
    show_url = f"https://ovinnederland.nl/memberlist.php?mode=viewprofile&un={user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
