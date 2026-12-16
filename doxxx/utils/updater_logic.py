import json
import sys
import time
from pathlib import Path
from typing import Optional, Tuple

from doxxx.cli.theme import Fore


from doxxx.core.version import get_remote_version, load_local_version
from doxxx.utils.update import update_self
from doxxx.core.helpers import _get_config_path, load_config, save_config_value
# Color configs
R = Fore.RED
G = Fore.GREEN
C = Fore.CYAN
Y = Fore.YELLOW
X = Fore.RESET

VERSION_URL = "https://raw.githubusercontent.com/legitbizXYZ/doxxx/main/doxxx/version.json"

# GitHub is asked at most this often; the answer is cached beside the config.
CHECK_INTERVAL_SECONDS = 24 * 60 * 60


def _parse_version(value: object) -> Optional[Tuple[int, ...]]:
    parts = str(value).strip().lstrip("v").split(".")
    if not parts or not all(part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts)


def is_newer(remote: object, local: object) -> bool:
    """True only when ``remote`` is a strictly higher numeric version than ``local``.

    Unparseable versions never count as newer, so a dev build or a missing
    version file is not offered a "new" release that may be older.
    """
    r, loc = _parse_version(remote), _parse_version(local)
    if r is None or loc is None:
        return False
    width = max(len(r), len(loc))
    return r + (0,) * (width - len(r)) > loc + (0,) * (width - len(loc))


def _cache_path() -> Path:
    return _get_config_path().parent / "update-check.json"


def _latest_version() -> Tuple[Optional[str], bool]:
    """Return ``(latest_version, fetched_now)``, asking GitHub at most once a day.

    A failed fetch is cached too, so an offline machine is not re-asked (and
    re-warned) on every run.
    """
    cache = _cache_path()
    now = time.time()
    try:
        data = json.loads(cache.read_text(encoding="utf-8"))
        if 0 <= now - float(data["checked_at"]) < CHECK_INTERVAL_SECONDS:
            latest = data.get("latest")
            return (str(latest) if latest is not None else None), False
    except (OSError, ValueError, KeyError, TypeError):
        pass

    latest = get_remote_version(VERSION_URL)
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"checked_at": now, "latest": latest}), encoding="utf-8")
    except OSError:
        pass
    return latest, True


def check_for_updates():
    if not load_config().get("auto_update_status", False):
        return

    try:
        latest_ver, fetched_now = _latest_version()
        current_ver, _ = load_local_version()

        if latest_ver is None:
            if fetched_now:
                print(f"[{Y}!{X}] {R}Could not reach GitHub, skipping update check.{X}")
            return

        if is_newer(latest_ver, current_ver):
            print(
                f"\n[!] New version available: "
                f"{R}{current_ver}{X} -> {C}{latest_ver}{X}\n"
            )

            if not sys.stdin.isatty():
                # Nobody to answer the prompt (piped, scripted, CI); never block on it.
                print(f"[{Y}i{X}] Run {C}doxxx -U{X} to update.")
                return

            choice = input(
                f"{Y}Do you want to update?{X} (y/n/d: {R}don't ask again{X}): "
            ).strip().lower()

            if choice == "y":
                if update_self():
                    print(f"[{G}+{X}] {G}Update successful. Please restart the tool.{X}")
                    sys.exit(0)
                print(f"[{Y}!{X}] Continuing with the installed version.")

            elif choice == "d":
                save_config_value("auto_update_status", False)
                print(f"[{Y}*{X}] {R}Auto-update checks disabled.{X}")

    except Exception as e:
        print(f"[{Y}!{X}] {R}Update check failed{X}: {e}")
