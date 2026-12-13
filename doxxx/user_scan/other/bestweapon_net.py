"""Bestweapon username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_bestweapon_net(user):
    url = f"https://bestweapon.net/author.php?author={user}"
    show_url = f"https://bestweapon.net/author.php?author={user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
