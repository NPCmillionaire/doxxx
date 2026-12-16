"""CLI tips, intelligence service recommendations, and operational hints."""

from typing import Optional, Sequence

from doxxx.cli.theme import (
    AMBER,
    BORDER,
    DIM,
    EMERALD,
    FG,
    GLYPH_AVAILABLE,
    GLYPH_ERROR,
    GLYPH_TAKEN,
    MUTED,
    ROSE,
    get_console,
    print_callout,
    print_category_header,
    print_status_line,
)
from doxxx.core.proxy import ProxyPoolStats
from doxxx.core.result import Result, Status
from doxxx.core.terminal import strip_terminal_controls

_BLOCKED_KEYWORDS = (
    "403",
    "429",
    "waf",
    "cloudflare",
    "timed out",
    "timeout",
    "curl: (28)",
    "connection closed",
    "rate limit",
)


def print_web_app_tip() -> None:
    """No-op: upstream web-app promo removed in doxxx."""
    return None


def print_proxy_summary(stats: Optional[ProxyPoolStats]) -> None:
    """Render a compact end-of-scan proxy pool health and retry recovery line."""
    if stats is None or stats.total == 0:
        return

    parts = [f"{stats.healthy}/{stats.total} healthy"]
    if stats.quarantined:
        parts.append(f"{stats.quarantined} quarantined")
    if stats.recovered:
        parts.append(f"recovered {stats.recovered} blocked check(s) via rotation")
    elif stats.retries:
        parts.append(f"{stats.retries} retry attempt(s)")
    if stats.direct_fallbacks:
        parts.append(f"{stats.direct_fallbacks} direct fallback(s)")

    kind = "warn" if stats.quarantined else ("ok" if stats.recovered else "info")
    print_status_line(kind, f"Proxies ({stats.strategy}): " + " · ".join(parts))


def print_proxy_tip(results: Sequence[Result], has_proxy: bool = False) -> None:
    """Surface regional / WAF blocks and recommend proxy routing if not already configured."""
    if has_proxy:
        return

    blocked_count = sum(
        1
        for r in results
        if r.status == Status.ERROR
        and any(kw in str(r.reason or "").lower() for kw in _BLOCKED_KEYWORDS)
    )

    if blocked_count > 0:
        body = (
            f"[{FG}]{blocked_count} site(s) were unreachable[/{FG}] "
            f"[{DIM}]due to regional blocks or rate limits (403/429/timeout).[/{DIM}]\n"
            f"[{MUTED}]Route scans with[/{MUTED}] [bold {EMERALD}]-P proxies.txt[/bold {EMERALD}]"
            f"[{MUTED}], [/{MUTED}][bold {EMERALD}]--proxy <url>[/bold {EMERALD}]"
            f"[{MUTED}], [/{MUTED}][bold {EMERALD}]--tor[/bold {EMERALD}]"
            f"[{MUTED}], or save a pool via [/{MUTED}][bold {EMERALD}]doxxx proxy add[/bold {EMERALD}]"
            f"[{MUTED}] + [/{MUTED}][bold {EMERALD}]--use-proxies[/bold {EMERALD}][{MUTED}].[/{MUTED}]"
        )
        print_callout("rate-limit / waf notice", body, accent=AMBER)


def print_hudson_remediation_tip() -> None:
    """Print security guidance when infostealer compromises are detected."""
    body = (
        f"[{FG}]All credentials saved on infected computers are at risk.[/{FG}]\n"
        f"[{MUTED}]Remediation tools:[/{MUTED}] [{EMERALD}]https://www.hudsonrock.com/free-tools[/{EMERALD}]"
    )
    print_callout("security notice", body, accent=AMBER)


def print_loud_skip_tip(skipped_count: int) -> None:
    """Explain why loud modules were skipped and how to enable them."""
    if skipped_count <= 0:
        return

    print_status_line(
        "warn",
        f"{skipped_count} loud module(s) skipped (may notify target via reset email). "
        "Pass --allow-loud to include them.",
    )


def print_phone_exposure_summary(results: Sequence[Result]) -> None:
    """Render clickable people-search manual-check and opt-out URLs in Research Noir style."""
    entries = [
        r
        for r in results
        if isinstance(r.extra, dict)
        and (r.extra.get("opt_out") or r.extra.get("check_manually"))
    ]
    if not entries:
        return

    console = get_console()
    print_category_header("exposure & opt-out links", console=console)

    for r in entries:
        site = strip_terminal_controls(r.site_name or "Unknown")
        if r.status == Status.TAKEN:
            glyph, st_style, label = GLYPH_TAKEN, f"bold {EMERALD}", "Listed"
        elif r.status == Status.AVAILABLE:
            glyph, st_style, label = GLYPH_AVAILABLE, ROSE, "Not Listed"
        else:
            glyph, st_style, label = GLYPH_ERROR, AMBER, "Manual check"

        console.print(
            f"  [{st_style}]{glyph}[/{st_style}] [bold {FG}]{site}[/bold {FG}] "
            f"[{BORDER}]·[/{BORDER}] [{st_style}]{label}[/{st_style}]"
        )
        links: list[tuple[str, str, str]] = []
        manual = r.extra.get("check_manually") or r.url
        if manual:
            links.append(("check", strip_terminal_controls(str(manual)), MUTED))
        opt_out = r.extra.get("opt_out")
        if opt_out:
            links.append(("opt-out", strip_terminal_controls(str(opt_out)), EMERALD))

        for idx, (lbl, url_text, color) in enumerate(links):
            connector = "└─" if idx == len(links) - 1 else "├─"
            console.print(
                f"    [{BORDER}]{connector}[/{BORDER}] [{DIM}]{lbl}:[/{DIM}] "
                f"[{color}]{url_text}[/{color}]",
                soft_wrap=True,
            )
