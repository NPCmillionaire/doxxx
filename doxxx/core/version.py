import json
import httpx
from pathlib import Path

from doxxx.core.proxy import get_proxy

SCRIPT_DIR = Path(__file__).parent
VERSION_FILE = SCRIPT_DIR.parent / "version.json"


def load_local_version():
    try:
        data = json.loads(VERSION_FILE.read_text())
        return data.get("version", "error_report_via_gh_issues"), data.get("version_type", "local")
    except FileNotFoundError:
        return "N/A", "file_missing"
    except json.JSONDecodeError:
        return "N/A", "json_error"
    except Exception:
        return "N/A", "error"


def get_remote_version(url):
    """Read the "version" field from a remote version.json."""
    try:
        return httpx.get(url, timeout=7, proxy=get_proxy()).json()["version"]
    except Exception:
        # The caller reports the failure; the raw error can carry proxy credentials.
        return None

if __name__ == "__main__":
    version, version_type = load_local_version()
    print(f"Version: {version}, Type: {version_type}")
