import importlib
import importlib.util
from types import ModuleType
from pathlib import Path
from typing import Dict, List, Optional
import httpx  # noqa: F401 (re-exported for callers referencing helpers.httpx)
import inspect
import json
import os
import random
import re
import functools
from dataclasses import dataclass
from typing import Any, Callable


# Pragmatic RFC 5322 / email-validator-style syntax check: an unquoted
# dot-atom local part, a dotted host name, and an alphabetic TLD. It does not
# accept quoted local parts, IP-address literals, or internationalized (IDN)
# domains — none of which the scanners target.
_EMAIL_LOCAL = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
_EMAIL_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
EMAIL_RE = re.compile(rf"{_EMAIL_LOCAL}@(?:{_EMAIL_LABEL}\.)+[A-Za-z]{{2,63}}")

LOUD_MODULES: Dict[str, List[str]] = {
    "user": [],
    "email": [
        "ravelry",
        "leetcode",
        "netflix",
        "made.porn",
        "flirtbate",
        "flirtic",
        "tutvused",
        "meetnfly",
        "date24",
        "svenvaher",
        "babestation",
        "flipkart",
        "ama",
        "buymeacoffee",
        "luarocks",
        "uniscore",
        "finch",
        "slowly",
        "heyjapan",
        "bnrlanguages",
        "bunpo",
        "hellochinese",
        "hanzii",
        "programminghub",
        "talkpal",
        "memrise",
        "duocards",
        "speakly",
        "linga",
        "dragongroot",
        "hoichoi",
        "fantasia",
        "couplejoy",
        "asafeer",
        "weverse",
        "cambly",
        "superlive",
        "medium",
        "cv.ee",
        "cv.lv",
        "cvkeskus",
        "cvonline.lt",
        "cvmarket.lv",
        "cvmarket.lt",
        "jobs.cz",
        "pulser",
        "hercul",
        "payhip",
        "jetpunk",
        "weawow",
        "talkme",
        "locanto",
    ],
    "phone": [],
}

EMAIL_DOMAIN_SCOPES: Dict[str, tuple[str, ...]] = {
    "global": (
        "gmail.com",
        "googlemail.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "msn.com",
        "yahoo.com",
        "ymail.com",
        "rocketmail.com",
        "icloud.com",
        "me.com",
        "mac.com",
        "proton.me",
        "protonmail.com",
        "pm.me",
        "aol.com",
        "mail.com",
        "gmx.com",
        "fastmail.com",
        "zoho.com",
        "zohomail.com",
        "tuta.com",
        "tutanota.com",
        "tutamail.com",
        "tuta.io",
        "keemail.me",
        "hey.com",
        "hushmail.com",
        "mailfence.com",
        "startmail.com",
        "mailbox.org",
        "posteo.de",
    ),
    "usa": (
        "comcast.net",
        "verizon.net",
        "att.net",
        "sbcglobal.net",
        "bellsouth.net",
        "charter.net",
        "spectrum.net",
        "cox.net",
        "earthlink.net",
        "juno.com",
        "netzero.net",
        "usa.com",
    ),
    "canada": (
        "shaw.ca",
        "rogers.com",
        "sympatico.ca",
        "bell.net",
        "videotron.ca",
        "telus.net",
        "cogeco.ca",
    ),
    "uk": (
        "btinternet.com",
        "btopenworld.com",
        "talktalk.net",
        "virginmedia.com",
        "sky.com",
        "blueyonder.co.uk",
        "ntlworld.com",
        "tiscali.co.uk",
        "live.co.uk",
        "hotmail.co.uk",
        "yahoo.co.uk",
    ),
    "ireland": (
        "eircom.net",
        "eir.ie",
        "hotmail.ie",
        "yahoo.ie",
    ),
    "germany": (
        "web.de",
        "gmx.de",
        "gmx.net",
        "t-online.de",
        "freenet.de",
        "mail.de",
        "arcor.de",
        "online.de",
    ),
    "austria": (
        "gmx.at",
        "aon.at",
        "chello.at",
        "inode.at",
        "utanet.at",
    ),
    "switzerland": (
        "bluewin.ch",
        "hispeed.ch",
        "gmx.ch",
        "sunrise.ch",
        "swissonline.ch",
    ),
    "france": (
        "orange.fr",
        "wanadoo.fr",
        "free.fr",
        "sfr.fr",
        "neuf.fr",
        "laposte.net",
        "bbox.fr",
        "numericable.fr",
        "club-internet.fr",
    ),
    "belgium": (
        "skynet.be",
        "proximus.be",
        "telenet.be",
        "scarlet.be",
        "voo.be",
    ),
    "netherlands": (
        "ziggo.nl",
        "kpnmail.nl",
        "planet.nl",
        "xs4all.nl",
        "hetnet.nl",
        "chello.nl",
        "upcmail.nl",
        "live.nl",
    ),
    "italy": (
        "libero.it",
        "virgilio.it",
        "alice.it",
        "tin.it",
        "tiscali.it",
        "email.it",
        "poste.it",
        "fastwebnet.it",
    ),
    "spain": (
        "telefonica.net",
        "movistar.es",
        "terra.es",
        "orange.es",
        "ono.com",
        "hotmail.es",
        "yahoo.es",
    ),
    "portugal": (
        "sapo.pt",
        "iol.pt",
        "netcabo.pt",
        "clix.pt",
        "mail.telepac.pt",
    ),
    "poland": (
        "wp.pl",
        "onet.pl",
        "op.pl",
        "interia.pl",
        "poczta.fm",
        "o2.pl",
        "tlen.pl",
        "gazeta.pl",
    ),
    "czechia": (
        "seznam.cz",
        "email.cz",
        "post.cz",
        "centrum.cz",
        "volny.cz",
        "atlas.cz",
    ),
    "slovakia": (
        "azet.sk",
        "centrum.sk",
        "post.sk",
        "zoznam.sk",
    ),
    "hungary": (
        "freemail.hu",
        "citromail.hu",
        "indamail.hu",
        "vipmail.hu",
    ),
    "romania": (
        "yahoo.ro",
        "email.ro",
        "home.ro",
        "rdslink.ro",
    ),
    "greece": (
        "otenet.gr",
        "forthnet.gr",
        "hol.gr",
        "in.gr",
    ),
    "turkey": (
        "mynet.com",
        "superonline.com",
        "ttmail.com",
        "windowslive.com",
    ),
    "nordics": (
        "telia.com",
        "live.se",
        "hotmail.se",
        "spray.se",
        "bredband.net",
        "mail.dk",
        "post.tele.dk",
        "stofanet.dk",
        "online.no",
        "start.no",
        "luukku.com",
        "kolumbus.fi",
        "suomi24.fi",
    ),
    "russia": (
        "mail.ru",
        "yandex.ru",
        "ya.ru",
        "rambler.ru",
        "bk.ru",
        "list.ru",
        "inbox.ru",
    ),
    "estonia": (
        "mail.ee",
        "hot.ee",
        "online.ee",
    ),
    "latvia": (
        "inbox.lv",
        "apollo.lv",
        "tvnet.lv",
    ),
    "lithuania": (
        "inbox.lt",
        "mail.lt",
        "takas.lt",
        "one.lt",
    ),
    "ukraine": (
        "ukr.net",
        "i.ua",
        "meta.ua",
        "bigmir.net",
    ),
    "belarus": (
        "tut.by",
        "mail.by",
    ),
    "china": (
        "qq.com",
        "foxmail.com",
        "163.com",
        "126.com",
        "yeah.net",
        "sina.com",
        "sina.cn",
        "sohu.com",
        "aliyun.com",
        "139.com",
        "189.cn",
        "21cn.com",
    ),
    "japan": (
        "yahoo.co.jp",
        "docomo.ne.jp",
        "ezweb.ne.jp",
        "au.com",
        "softbank.ne.jp",
        "i.softbank.jp",
        "rakuten.jp",
        "nifty.com",
        "biglobe.ne.jp",
        "ocn.ne.jp",
        "goo.jp",
        "excite.co.jp",
    ),
    "korea": (
        "naver.com",
        "daum.net",
        "hanmail.net",
        "nate.com",
        "kakao.com",
    ),
    "india": (
        "rediffmail.com",
        "indiatimes.com",
        "sify.com",
        "yahoo.co.in",
        "hotmail.co.in",
        "airtelmail.in",
    ),
    "australia": (
        "bigpond.com",
        "bigpond.net.au",
        "optusnet.com.au",
        "iinet.net.au",
        "internode.on.net",
        "tpg.com.au",
        "westnet.com.au",
    ),
    "new_zealand": (
        "xtra.co.nz",
        "vodafone.co.nz",
        "ihug.co.nz",
        "slingshot.co.nz",
    ),
    "brazil": (
        "uol.com.br",
        "bol.com.br",
        "terra.com.br",
        "ig.com.br",
        "globo.com",
        "r7.com",
    ),
    "mexico": (
        "prodigy.net.mx",
        "hotmail.com.mx",
        "yahoo.com.mx",
    ),
    "argentina": (
        "arnet.com.ar",
        "fibertel.com.ar",
        "speedy.com.ar",
        "ciudad.com.ar",
        "yahoo.com.ar",
    ),
    "chile": (
        "vtr.net",
        "entelchile.net",
        "terra.cl",
        "hotmail.cl",
        "yahoo.cl",
    ),
    "colombia": (
        "une.net.co",
        "etb.net.co",
        "hotmail.com.co",
        "yahoo.com.co",
    ),
    "south_africa": (
        "webmail.co.za",
        "mweb.co.za",
        "vodamail.co.za",
        "telkomsa.net",
    ),
    "israel": (
        "walla.co.il",
        "bezeqint.net",
        "netvision.net.il",
        "012.net.il",
    ),
}

# User config (preferences, API keys) lives beside the saved proxy pool, outside
# the installed package: site-packages is replaced on every upgrade and may be
# shared or read-only.
CONFIG_PATH = Path.home() / ".config" / "doxxx" / "config.json"
# Where releases before the move kept it. Read once to carry preferences over.
LEGACY_CONFIG_PATH = Path(__file__).parent.parent / "config.json"

DEFAULT_CONFIG: Dict[str, Any] = {
    "auto_update_status": True,
    "auto_hudson_prompt": True,
    "auto_loud_single_module_prompt": True,
}


@dataclass(frozen=True)
class ScanConfig:
    allow_loud: bool = False
    no_nsfw: bool = False
    show_all: bool = False
    verbose: bool = False
    timeout: Optional[float] = None

_global_timeout: Optional[float] = None

def set_global_timeout(timeout: Optional[float]) -> None:
    global _global_timeout
    _global_timeout = timeout

def get_global_timeout() -> Optional[float]:
    return _global_timeout


def is_valid_email(email: str) -> bool:
    if not email or len(email) > 254:
        return False
    local, _, domain = email.rpartition("@")
    if len(local) > 64 or len(domain) > 253:
        return False
    return bool(EMAIL_RE.fullmatch(email))


def parse_email_domain_scopes(value: str) -> tuple[str, ...]:
    requested = tuple(scope.strip().lower() for scope in value.split(",") if scope.strip())
    unknown = [
        scope for scope in requested if scope != "all" and scope not in EMAIL_DOMAIN_SCOPES
    ]
    if unknown:
        valid = ", ".join(("all", *sorted(EMAIL_DOMAIN_SCOPES)))
        raise ValueError(
            f"Unknown email domain scope '{unknown[0]}'. Valid scopes: {valid}"
        )
    seen: set[str] = set()
    domains = []
    for scope in requested:
        scopes = EMAIL_DOMAIN_SCOPES if scope == "all" else (scope,)
        for scope_name in scopes:
            for domain in EMAIL_DOMAIN_SCOPES[scope_name]:
                if domain not in seen:
                    seen.add(domain)
                    domains.append(domain)
    return tuple(domains)


def get_site_name(module) -> str:
    # Modules whose filename isn't a domain (e.g. phone ``enum_dns``) set SITE_NAME.
    override = getattr(module, "SITE_NAME", None)
    if isinstance(override, str) and override:
        return override
    name = module.__name__.split(".")[-1].capitalize().replace("_", ".")
    if name == "X":
        return "X (Twitter)"
    return name


@functools.lru_cache(maxsize=None)
def load_modules(category_path: Path) -> List[ModuleType]:
    modules = []
    for file in category_path.glob("*.py"):
        if file.name == "__init__.py":
            continue
        spec = importlib.util.spec_from_file_location(file.stem, str(file))
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        modules.append(module)
    return modules


@functools.lru_cache(maxsize=None)
def load_categories(is_email: bool = False, no_nsfw: bool = False) -> Dict[str, Path]:
    folder_name = "email_scan" if is_email else "user_scan"
    root = Path(__file__).resolve().parent.parent / folder_name
    categories = {}

    for subfolder in root.iterdir():
        if (
            subfolder.is_dir()
            and subfolder.name.lower() not in ["cli", "utils", "core"]
            and "__" not in subfolder.name  # Removes __pycache__
        ):
            if no_nsfw and subfolder.name == "adult":
                continue
            categories[subfolder.name] = subfolder.resolve()

    return categories


@functools.lru_cache(maxsize=None)
def load_phone_categories(no_nsfw: bool = False) -> Dict[str, Path]:
    root = Path(__file__).resolve().parent.parent / "phone_scan"
    return {
        sub.name: sub.resolve()
        for sub in root.iterdir()
        if sub.is_dir() and "__" not in sub.name and not (no_nsfw and sub.name == "adult")
    }


def find_phone_module(name: str, no_nsfw: bool = False) -> List[ModuleType]:
    name = _module_key(name)
    return [
        module
        for category_path in load_phone_categories(no_nsfw).values()
        for module in load_modules(category_path)
        if module.__name__.split(".")[-1].lower() == name
    ]


def is_loud(name: str, is_email: bool = False, kind: Optional[str] = None) -> bool:
    key = kind or ("email" if is_email else "user")
    return name.lower() in LOUD_MODULES.get(key, [])


def get_scan_func(module) -> Optional[Callable[[str], Any]]:
    for attr_name in dir(module):
        if not attr_name.startswith("validate_"):
            continue

        f = getattr(module, attr_name)
        if inspect.isfunction(f) or inspect.iscoroutinefunction(f):
            return f
    return None


def _module_key(name: str) -> str:
    """Normalize a module filename or display name (``Cv.ee``, ``ENUM DNS``) to its stem."""
    return re.sub(r"[\s.]+", "_", name.strip().lower())


def find_module(name: str, is_email: bool = False, no_nsfw: bool = False) -> List[ModuleType]:
    name = _module_key(name)

    return [
        module
        for category_path in load_categories(is_email, no_nsfw).values()
        for module in load_modules(category_path)
        if module.__name__.split(".")[-1].lower() == name
    ]


def find_category(module: ModuleType) -> str | None:
    module_file = getattr(module, "__file__", None)
    if not module_file:
        return None

    category = Path(module_file).parent.name.lower()
    if (
        category in load_categories(False)
        or category in load_categories(True)
        or category in load_phone_categories()
    ):
        return category.capitalize()

    return None


from doxxx.core.proxy import (  # noqa: E402, F401
    ProxyCheckResult,
    ProxyManager,
    ProxyPoolStats,
    TOR_DEFAULT_PROXY,
    bind_proxy,
    get_proxy,
    get_proxy_count,
    get_proxy_manager,
    mask_proxy,
    normalize_proxy,
    parse_proxy_lines,
    sanitize_proxy_text,
    set_proxy_manager,
    validate_proxies,
    validate_proxies_detailed,
)


# Function to return random user agent


def get_random_user_agent():
    agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36 Edg/144.0.0.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/19.0 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:147.0) Gecko/20100101 Firefox/147.0",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/19.0 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 15; Pixel 9 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Mobile Safari/537.36",
        "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Mobile Safari/537.36",
    ]
    """return random"""
    random_agent = random.choice(agents)
    return random_agent


def _get_config_path(path: str | Path | None = None) -> Path:
    """
    Determine the config path in this order:
      1. explicit path argument (if provided)
      2. environment variable DOXX_CONFIG (if set)
      3. default CONFIG_PATH
    """
    if path:
        return Path(path)
    env = os.environ.get("DOXX_CONFIG")
    if env:
        return Path(env)
    return CONFIG_PATH


def _read_config_file(cp: Path) -> Optional[dict]:
    try:
        data = json.loads(cp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _write_config_file(cp: Path, content: dict) -> None:
    """Write the config readable by its owner only (it can hold API keys), via a
    temp file and an atomic rename so an interrupted write never empties it."""
    import tempfile

    cp.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(cp.parent), prefix=".config.", suffix=".tmp")
    try:
        os.chmod(tmp_name, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(content, indent=2))
        os.replace(tmp_name, cp)
    except BaseException:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def load_config(path: str | Path | None = None) -> dict:
    cp = _get_config_path(path)
    if cp.exists():
        data = _read_config_file(cp)
        if data is not None:
            return data
        # Unreadable or hand-edited into invalid JSON: run on defaults, but
        # never overwrite the file, which may still hold the user's API keys.
        return dict(DEFAULT_CONFIG)

    content = dict(DEFAULT_CONFIG)
    if cp == CONFIG_PATH and LEGACY_CONFIG_PATH.exists():
        content.update(_read_config_file(LEGACY_CONFIG_PATH) or {})
    try:
        _write_config_file(cp, content)
    except OSError:
        pass  # read-only home or config dir: defaults still work for this run
    return content


def save_config_value(key: str, value: Any, path: str | Path | None = None):
    """Generic helper to update any specific key in the config."""
    cp = _get_config_path(path)
    if cp.exists() and _read_config_file(cp) is None:
        # load_config() runs on defaults for an unreadable file; writing those
        # back would destroy whatever else it holds (API keys).
        raise OSError(f"{cp} is not valid JSON; fix or remove it before saving preferences")
    content = load_config(path)
    content[key] = value
    _write_config_file(cp, content)


def get_api_key(
    env_var: str,
    config_key: Optional[str] = None,
    path: str | Path | None = None,
) -> Optional[str]:
    """Read an optional third-party API credential from env or config.json.

    Checks ``os.environ[env_var]`` first, then ``config["api_keys"][config_key]``
    without creating a new config file if none exists.
    """
    env_val = os.environ.get(env_var, "").strip()
    if env_val:
        return env_val

    cp = _get_config_path(path)
    candidates = [cp]
    if cp == CONFIG_PATH and not cp.exists():
        # Not migrated yet (only load_config() migrates, and MCP/library callers
        # may never run it): the keys may still be in the old in-package file.
        candidates.append(LEGACY_CONFIG_PATH)
    lookup_key = config_key or env_var.lower()
    for candidate in candidates:
        content = _read_config_file(candidate) if candidate.exists() else None
        api_keys = content.get("api_keys") if isinstance(content, dict) else None
        if not isinstance(api_keys, dict):
            continue
        raw = api_keys.get(lookup_key) or api_keys.get(env_var)
        if isinstance(raw, str) and raw.strip():
            return raw.strip()
    return None
