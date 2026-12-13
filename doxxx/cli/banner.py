"""legit{biz} —research CLI banners for doxxx.

Two variants (house style — see AGENTS.md "Visual identity"):

* ``print_full_banner`` — wordmark, tagline, live stats, plug, rotating tip.
  Shown on ``--help`` / bare ``doxxx``.
* ``print_banner`` — one-line compact header shown on every scan run.
"""

from __future__ import annotations

import random
from pathlib import Path

from rich.console import Console
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from doxxx.cli.theme import (
    AMBER,
    BORDER,
    DIM,
    EMERALD,
    EMERALD_DIM,
    FG,
    MUTED,
    get_console,
)
from doxxx.core.version import load_local_version

version, version_type = load_local_version()

REPO_URL = "https://github.com/legitbizXYZ/doxxx"
BRAND_TAG = "legit{biz} —research"
BRAND_URL = "research.legitbiz.xyz"
BRAND_PLUG = "we find it before they do."
TAGLINE = "the internet has a better memory than your ex."

SCAN_DIRS = ("user_scan", "email_scan", "phone_scan")
FULL_BANNER_MIN_WIDTH = 60

WORDMARK = (
    "██████╗  ██████╗ ██╗  ██╗██╗  ██╗██╗  ██╗",
    "██╔══██╗██╔═══██╗╚██╗██╔╝╚██╗██╔╝╚██╗██╔╝",
    "██║  ██║██║   ██║ ╚███╔╝  ╚███╔╝  ╚███╔╝ ",
    "██║  ██║██║   ██║ ██╔██╗  ██╔██╗  ██╔██╗ ",
    "██████╔╝╚██████╔╝██╔╝ ██╗██╔╝ ██╗██╔╝ ██╗",
    "╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝",
)

FIELD_TIPS = (
    '--cross-scan --cross-depth 2 pivots through bio links and rel="me".',
    "--tor or -P routes every request through a fail-closed proxy pool.",
    "-f pdf builds a Research Noir dossier with embedded avatars.",
    "blocked responses report Error, never a fake verdict.",
    "--email-domains all expands a handle into 273 candidate inboxes.",
    "--hudson checks infostealer logs for the target (asks first).",
    "doxxx-mcp lets your AI agent run scans over stdio.",
)


def count_modules(root: Path | None = None) -> tuple[int, int]:
    """Count scan modules and categories by globbing — no imports."""
    base = root or Path(__file__).resolve().parent.parent
    modules = categories = 0
    for scan_dir in SCAN_DIRS:
        folder = base / scan_dir
        if not folder.is_dir():
            continue
        for category in folder.iterdir():
            if not category.is_dir() or category.name.startswith("__"):
                continue
            found = [f for f in category.glob("*.py") if f.name != "__init__.py"]
            if found:
                categories += 1
                modules += len(found)
    return modules, categories


def route_label(tor: bool, proxy_count: int) -> tuple[str, bool]:
    """Return (label, is_routed) for the active network route."""
    if tor:
        return "tor", True
    if proxy_count > 0:
        return f"proxy ×{proxy_count}", True
    return "direct", False


def _route_text(route: tuple[str, bool]) -> Text:
    label, safe = route
    text = Text()
    text.append("route: ", style=DIM)
    text.append(label, style=EMERALD if safe else AMBER)
    text.append(" ●" if safe else " ▲", style=EMERALD if safe else AMBER)
    return text


def print_banner(
    route: tuple[str, bool] | None = None,
    console: Console | None = None,
) -> None:
    """Compact one-line header for scan runs."""
    out = console or get_console()
    modules, _ = count_modules()

    left = Text()
    left.append(" ▄▄ ", style=f"bold {EMERALD}")
    left.append("doxxx", style=f"bold {FG}")
    left.append(f" v{version}", style=DIM)
    left.append(" ─ ", style=BORDER)
    left.append(f"{modules:,} modules", style=MUTED)
    if route is not None:
        left.append(" ─ ", style=BORDER)
        left.append_text(_route_text(route))

    right = Text(BRAND_TAG + " ", style=MUTED)

    row = Table.grid(expand=True)
    row.add_column(justify="left", ratio=1, no_wrap=True, overflow="ellipsis")
    row.add_column(justify="right", no_wrap=True)
    row.add_row(left, right)
    out.print(row)


def print_full_banner(console: Console | None = None) -> None:
    """Full help-screen banner: wordmark, stats, plug, tip."""
    out = console or get_console()
    if out.width < FULL_BANNER_MIN_WIDTH:
        print_banner(console=out)
        out.print(Rule(characters="─", style=BORDER))
        return

    side = (
        Text(f"v{version}", style=DIM),
        Text("local-first osint", style=MUTED),
        Text("{zero telemetry}", style=EMERALD_DIM),
        Text("{zero rent}", style=EMERALD_DIM),
        Text(""),
        Text(""),
    )
    out.print()
    for i, (mark, extra) in enumerate(zip(WORDMARK, side)):
        line = Text(" ")
        line.append(mark, style=f"bold {EMERALD}" if i < 5 else EMERALD_DIM)
        line.append("     ")
        line.append_text(extra)
        out.print(line, no_wrap=True, overflow="crop")
    out.print(Text(f" {TAGLINE}", style=MUTED))

    modules, categories = count_modules()
    stats = Text(" ")
    for value, label in ((f"{modules:,}", "modules"), (str(categories), "categories")):
        stats.append("● ", style=EMERALD)
        stats.append(value, style=f"bold {FG}")
        stats.append(f" {label}   ", style=MUTED)
    stats.append("▲ ", style=AMBER)
    stats.append("route: direct", style=DIM)
    stats.append(" (--tor / -P)", style=DIM)

    out.print(Rule(characters="─", style=BORDER))
    out.print(stats, no_wrap=True, overflow="ellipsis")
    out.print(Rule(characters="─", style=BORDER))

    plug1 = Text(" ┃ ", style=EMERALD)
    plug1.append(BRAND_TAG, style=f"bold {FG}")
    plug1.append("   ")
    plug1.append(BRAND_URL, style=f"underline {EMERALD}")
    plug2 = Text(" ┃ ", style=EMERALD)
    plug2.append(BRAND_PLUG, style=MUTED)
    out.print(plug1)
    out.print(plug2)

    tip = Text(" tip › ", style=f"bold {EMERALD}")
    tip.append(random.choice(FIELD_TIPS), style=DIM)
    out.print(tip, no_wrap=True, overflow="ellipsis")
    out.print()


if __name__ == "__main__":
    print_full_banner()
    print_banner(route=route_label(tor=False, proxy_count=0))
