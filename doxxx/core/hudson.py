import sys
from typing import Any, Dict, List
from urllib.parse import urlencode

import httpx

from doxxx.cli.theme import Fore, Style
from doxxx.cli.tips import print_hudson_remediation_tip
from doxxx.core.helpers import load_config, save_config_value
from doxxx.core.result import Result
from doxxx.core.terminal import strip_terminal_controls

# Color configs
R = Fore.RED
G = Fore.GREEN
C = Fore.CYAN
Y = Fore.YELLOW
M = Fore.MAGENTA
X = Style.RESET_ALL

def update_hudson_preference(show_prompt: bool):
    """Persist the prompt preference in the user config."""
    try:
        save_config_value("auto_hudson_prompt", show_prompt)
    except OSError as e:
        print(f"{Y}[!] Could not save the preference: {e}{X}")

def check_hudson_permission(target: str) -> bool:
    """Disclaimers and prompts based on user config."""
    config = load_config()

    # If the user already set this to false, skip the prompt and run
    if not config.get("auto_hudson_prompt", True):
        return True

    if not sys.stdin.isatty():
        print(f"{Y}[i] Hudson Rock skipped: non-interactive session, nowhere to ask for consent.{X}")
        print(f"{Y}    Run it from a terminal once and answer 'd' to stop being asked.{X}")
        return False

    print(f"\n{Y}[!] PRIVACY NOTICE & DISCLAIMER:{X}")
    print("    Hudson Rock is a third-party intelligence service.")
    print(f"    By proceeding, the identifier '{C}{strip_terminal_controls(target)}{Y}' will be sent to their API.")
    print(f"    They may log queries. We are not responsible for their data handling.{X}")

    while True:
        choice = input(f"\n{C}Query Hudson Rock? (y/n/d for don't ask again): {X}").lower().strip()
        if choice == 'y':
            return True
        elif choice == 'n':
            print(f"{Y}[i] Hudson Rock scan skipped.{X}")
            return False
        elif choice == 'd':
            update_hudson_preference(False)
            print(f"{G}[+] Preference saved. You won't be prompted again.{X}")
            return True
        else:
            print(f"{R}[!] Please enter 'y', 'n', or 'd'.{X}")

def _as_list(value) -> list:
    """The API sends lists, but a bare string must not be joined letter by letter."""
    if not value:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value if v]
    return [str(value)]


def run_hudson_scan(target: str, is_email: bool = False) -> List[Result]:
    """
    Fetch and display intelligence from Hudson Rock's OSINT API.

    Returns one Found result per infection (so ``-o`` exports carry them),
    a single Not Found when the target is clean, an Error when the API could
    not be queried, and nothing when the user declined the query.
    """
    # Permission check using the new logic
    if not check_hudson_permission(target):
        return []

    base_url = "https://cavalier.hudsonrock.com/api/json/v2/osint-tools/"
    endpoint = "search-by-email" if is_email else "search-by-username"
    param = "email" if is_email else "username"

    url = f"{base_url}{endpoint}"
    meta: Dict[str, Any] = {
        "site_name": "Hudson Rock",
        "category": "Infostealer",
        "username": target,
        "is_email": is_email,
        "url": f"{url}?{urlencode({param: target})}",
    }
    shown = strip_terminal_controls

    print(f"\n{M}== HUDSON ROCK INFOSTEALER INTELLIGENCE =={X}")
    print(f"{C}[i] Attribution: Data provided by Hudson Rock (https://www.hudsonrock.com){X}")
    print(f"{C}[*] Querying Hudson Rock for {shown(target)}...{X}")

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, params={param: target})

            if response.status_code == 200:
                data = response.json()
                stealers = data.get("stealers", [])

                if not stealers:
                    print(f"{G}[✔] No infostealer infections found for this {param}.{X}")
                    return [Result.available(**meta)]

                total_stealers = len(stealers)
                print(f"{R}[!] FOUND {total_stealers} INFOSTEALER INFECTION(S) ASSOCIATED WITH THIS {param.upper()}!{X}")

                results: List[Result] = []
                for i, stealer in enumerate(stealers, 1):
                    antiviruses = _as_list(stealer.get("antiviruses"))
                    top_logins = _as_list(stealer.get("top_logins"))
                    print(f"\n  {Y}Infection #{i}:{X}")
                    print(f"    - Stealer Family: {shown(stealer.get('stealer_family', 'Unknown'))}")
                    print(f"    - Date Compromised: {shown(stealer.get('date_compromised', 'Unknown'))}")
                    print(f"    - Operating System: {shown(stealer.get('operating_system', 'Unknown'))}")
                    print(f"    - Computer Name: {shown(stealer.get('computer_name', 'Unknown'))}")
                    if antiviruses:
                        print(f"    - Antiviruses: {shown(', '.join(antiviruses))}")
                    if top_logins:
                        print(f"    - Sample Logins Found: {shown(', '.join(top_logins[:3]))}...")

                    results.append(
                        Result.taken(
                            extra={
                                "stealer_family": stealer.get("stealer_family"),
                                "date_compromised": stealer.get("date_compromised"),
                                "operating_system": stealer.get("operating_system"),
                                "computer_name": stealer.get("computer_name"),
                                "antiviruses": ", ".join(antiviruses),
                                "top_logins": ", ".join(top_logins),
                            },
                            **meta,
                        )
                    )

                print_hudson_remediation_tip()
                return results

            elif response.status_code == 404:
                print(f"{G}[✔] No data found for this {param} in Hudson Rock database.{X}")
                return [Result.available(**meta)]
            else:
                print(f"{R}[✘] Hudson Rock API error: HTTP {response.status_code}{X}")
                return [Result.error(f"Hudson Rock API error: HTTP {response.status_code}", **meta)]

    except Exception as e:
        print(f"{R}[✘] Error connecting to Hudson Rock: {e}{X}")
        return [Result.error(e, **meta)]
