"""Shared checks for modules that look an account up as ``{name}.platform.tld``."""

import re
from typing import Optional

_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")

# Infrastructure names a platform keeps for itself: they serve its marketing
# site, app, status page or docs, never a customer's account. Several of them
# answered as accounts before this check (www.beehiiv.com, app.circle.so).
# Platform-run sites such as demo.ghost.io or community.circle.so are real sites
# and are not listed.
RESERVED_LABELS = frozenset(
    {
        "www", "app", "apps", "api", "admin", "help", "support", "status", "docs",
        "mail", "email", "webmail", "dashboard", "login", "signin", "signup",
        "auth", "sso", "account", "accounts", "billing", "cdn", "static",
        "assets", "media", "images", "img", "staging", "dev", "beta", "preview",
        "ftp", "smtp", "imap", "pop", "ns1", "ns2", "vpn", "git", "developer",
        "developers",
    }
)


def label_problem(user: str) -> Optional[str]:
    """Why ``user`` cannot be looked up as a subdomain, or None when it can."""
    if not _LABEL.fullmatch(user or ""):
        return "not a valid subdomain name"
    if user.lower() in RESERVED_LABELS:
        return "reserved for the platform's own services"
    return None


def on_domain(host: str, *roots: str) -> bool:
    """True when ``host`` is one of ``roots`` or a subdomain of one."""
    host = (host or "").lower().rstrip(".")
    return bool(host) and any(host == root or host.endswith("." + root) for root in roots)
