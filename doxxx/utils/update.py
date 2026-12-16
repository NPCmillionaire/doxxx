import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

from doxxx.cli.theme import Fore

# Updates install from the GitHub fork (latest main), not the PyPI release.
GIT_URL = "git+https://github.com/legitbizXYZ/doxxx.git"

def get_version(package_name):
    try:
        from importlib.metadata import version  # Python 3.8+
        return version(package_name)
    except Exception:
        return "Unknown"


def _in_uv_tool_env() -> bool:
    """uv writes a receipt into every environment it creates with ``uv tool install``."""
    return (Path(sys.prefix) / "uv-receipt.toml").is_file()


def _installer_command() -> Optional[List[str]]:
    """The command that upgrades the environment this interpreter runs in.

    uv tool environments ship without pip, and installing into one with pip
    would desync uv's receipt, so they are upgraded through uv itself.
    """
    uv = shutil.which("uv")
    if uv and _in_uv_tool_env():
        return [uv, "tool", "install", "--force", GIT_URL]
    if importlib.util.find_spec("pip") is not None:
        return [sys.executable, "-m", "pip", "install", "--upgrade", GIT_URL]
    if uv:
        return [uv, "pip", "install", "--python", sys.executable, "--upgrade", GIT_URL]
    return None


def update_self() -> bool:
    """Upgrade doxxx in place. Returns True only when the installer succeeded."""
    command = _installer_command()
    if command is None:
        print(
            f"{Fore.RED}Failed to update doxxx: this environment has neither pip nor uv. "
            f"Reinstall with: pipx install --force {GIT_URL}{Fore.RESET}"
        )
        return False

    print(f"Updating doxxx from GitHub using {Path(command[0]).name}...\n")
    try:
        subprocess.check_call(command)
    except (subprocess.CalledProcessError, OSError) as e:
        print(f"{Fore.RED}Failed to update doxxx: {e}{Fore.RESET}")
        return False

    doxx_ver = get_version("doxxx")

    print("\nInstalled Version:")
    print(f"   • doxxx: {doxx_ver}")
    return True

if __name__ == "__main__":
    doxx_ver = get_version("doxxx")
    print(doxx_ver)
