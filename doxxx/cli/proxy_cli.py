"""Research Noir CLI commands and UX helpers for managing and using proxy pools."""

from __future__ import annotations

import argparse
from collections import Counter
from statistics import median
import sys
from typing import Optional, Sequence
from urllib.parse import urlsplit

from rich import box
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from doxxx.cli.theme import (
    AMBER,
    BORDER,
    DIM,
    EMERALD,
    EMERALD_DIM,
    FG,
    MUTED,
    ROSE,
    TRACK,
    get_console,
    print_callout,
    print_status_line,
)
from doxxx.cli.help_formatter import ResearchNoirArgumentParser
from doxxx.core import limits
from doxxx.core.proxy import (
    PROXY_FETCH_PROTOCOLS,
    PROXY_STRATEGIES,
    TOR_DEFAULT_PROXY,
    ProxyCheckResult,
    add_saved_proxies,
    clear_saved_proxies,
    fetch_public_proxies,
    get_saved_proxies_path,
    load_saved_proxies,
    mask_proxy,
    parse_proxy_lines,
    proxy_scheme,
    save_proxies,
    set_proxy_manager,
    validate_proxies_detailed,
)


def _make_validation_progress() -> Progress:
    return Progress(
        SpinnerColumn(spinner_name="dots", style=EMERALD),
        TextColumn("{task.description}"),
        BarColumn(
            bar_width=24,
            style=TRACK,
            complete_style=EMERALD,
            finished_style=EMERALD,
            pulse_style=EMERALD_DIM,
        ),
        MofNCompleteColumn(),
        TextColumn(f"[{DIM}]·[/{DIM}]"),
        TextColumn(f"[{EMERALD}]{{task.fields[alive]}} alive[/{EMERALD}]"),
        TextColumn(f"[{DIM}]·[/{DIM}]"),
        TimeElapsedColumn(),
        transient=True,
        console=get_console(),
    )


def _format_latency(ms: Optional[float]) -> str:
    if ms is None:
        return f"[{DIM}]—[/{DIM}]"
    if ms < 400:
        color = EMERALD
    elif ms < 1500:
        color = AMBER
    else:
        color = ROSE
    return f"[{color}]{ms:.0f}ms[/{color}]"


def _has_auth(proxy: str) -> bool:
    try:
        parsed = urlsplit(proxy)
        return parsed.username is not None or parsed.password is not None
    except ValueError:
        return "@" in proxy


def validate_with_progress(
    proxies: Sequence[str], *, timeout: float = 5.0, max_workers: int = 100
) -> list[ProxyCheckResult]:
    """Validate proxies concurrently with a live Research Noir progress bar."""
    if not proxies:
        return []
    alive = 0
    with _make_validation_progress() as progress:
        task_id = progress.add_task(
            f"[{FG}]validating proxies[/{FG}]", total=len(proxies), alive=0
        )

        def _on_result(res: ProxyCheckResult) -> None:
            nonlocal alive
            if res.ok:
                alive += 1
            progress.advance(task_id)
            progress.update(task_id, alive=alive)

        return validate_proxies_detailed(
            proxies, timeout=timeout, max_workers=max_workers, on_result=_on_result
        )


def _summarize_validation(results: Sequence[ProxyCheckResult]) -> tuple[list[ProxyCheckResult], str]:
    ok_results = sorted(
        (r for r in results if r.ok),
        key=lambda r: r.latency_ms if r.latency_ms is not None else float("inf"),
    )
    dead_results = [r for r in results if not r.ok]
    parts = [f"{len(ok_results)}/{len(results)} reachable"]
    latencies = [r.latency_ms for r in ok_results if r.latency_ms is not None]
    if latencies:
        parts.append(f"median {median(latencies):.0f}ms")
    if dead_results:
        counts = Counter(r.error_kind for r in dead_results)
        breakdown = ", ".join(f"{n} {k}" for k, n in counts.most_common())
        parts.append(f"{len(dead_results)} dropped ({breakdown})")
    return ok_results, " · ".join(parts)


def render_proxy_test_table(results: Sequence[ProxyCheckResult]) -> None:
    """Display proxy health check results as a Research Noir Rich table."""
    console = get_console()
    table = Table(
        box=box.ROUNDED,
        border_style=BORDER,
        header_style=f"bold {FG}",
        padding=(0, 1),
    )
    table.add_column("#", style=DIM, justify="right")
    table.add_column("Proxy", style=FG)
    table.add_column("Scheme", style=MUTED)
    table.add_column("Latency", justify="right")
    table.add_column("Status")

    ordered = sorted(
        results,
        key=lambda r: (
            not r.ok,
            r.latency_ms if r.latency_ms is not None else float("inf"),
        ),
    )
    for idx, res in enumerate(ordered, start=1):
        status = (
            f"[bold {EMERALD}]● OK[/bold {EMERALD}]"
            if res.ok
            else f"[{ROSE}]○ {res.error_kind.upper()}[/{ROSE}] [{DIM}]{res.detail}[/{DIM}]"
        )
        table.add_row(
            str(idx),
            mask_proxy(res.proxy),
            proxy_scheme(res.proxy),
            _format_latency(res.latency_ms if res.ok else None),
            status,
        )

    console.print()
    console.print(table)
    _, summary = _summarize_validation(results)
    print_status_line("ok" if any(r.ok for r in results) else "error", summary)


def configure_scan_proxies(args) -> bool:
    """Resolve CLI proxy flags, validate if requested, and initialize the global pool.

    Returns ``True`` when a proxy pool is active for the scan, ``False`` otherwise.
    Exits with status 1 on invalid/empty proxy configuration.
    """
    raw_entries: list[str] = []
    sources: list[str] = []

    if getattr(args, "tor", False):
        raw_entries.append(TOR_DEFAULT_PROXY)
        sources.append("tor")

    cli_proxies = getattr(args, "proxy", None) or []
    if cli_proxies:
        for item in cli_proxies:
            raw_entries.extend(part.strip() for part in item.split(",") if part.strip())
        sources.append("cli")

    proxy_file = getattr(args, "proxy_file", None)
    if proxy_file:
        try:
            with open(proxy_file, "r", encoding="utf-8") as f:
                raw_entries.extend(f.read().splitlines())
            sources.append(proxy_file)
        except FileNotFoundError:
            print_status_line("error", f"Proxy file not found: {proxy_file}")
            sys.exit(1)
        except Exception as e:
            print_status_line("error", f"Error loading proxies from {proxy_file}: {e}")
            sys.exit(1)

    if getattr(args, "use_proxies", False):
        saved = load_saved_proxies()
        if not saved:
            saved_path = get_saved_proxies_path()
            print_status_line(
                "error",
                f"No saved proxies found at {saved_path}. Add some with: doxxx proxy add <proxy_or_file>",
            )
            sys.exit(1)
        raw_entries.extend(saved)
        sources.append("saved pool")

    if not raw_entries:
        return False

    try:
        proxies = parse_proxy_lines(raw_entries)
    except ValueError as e:
        print_status_line("error", str(e))
        sys.exit(1)

    if not proxies:
        print_status_line("error", "No valid proxies found in provided input.")
        sys.exit(1)

    latencies: dict[str, float] = {}
    if getattr(args, "validate_proxies", False):
        val_timeout = getattr(args, "timeout", None) or 5.0
        check_results = validate_with_progress(proxies, timeout=min(float(val_timeout), 10.0))
        ok_results, summary = _summarize_validation(check_results)
        if not ok_results:
            print_status_line("error", f"No reachable proxies found ({summary})")
            sys.exit(1)
        print_status_line("ok", f"Proxy validation: {summary}")
        proxies = [r.proxy for r in ok_results]
        latencies = {
            r.proxy: r.latency_ms for r in ok_results if r.latency_ms is not None
        }

    strategy = getattr(args, "proxy_strategy", "smart") or "smart"
    fallback_direct = bool(getattr(args, "proxy_fallback", False))
    max_retries = getattr(args, "proxy_retries", None)

    manager = set_proxy_manager(
        proxies=proxies,
        strategy=strategy,
        fallback_direct=fallback_direct,
        max_retries=max_retries,
        latencies=latencies or None,
    )
    assert manager is not None

    mode = "direct-fallback" if manager.fallback_direct else "fail-closed"
    if len(proxies) == 1 and proxies[0] == TOR_DEFAULT_PROXY:
        label = f"Tor ({TOR_DEFAULT_PROXY})"
    elif len(proxies) == 1:
        label = mask_proxy(proxies[0])
    else:
        label = f"{manager.count()} proxies ({', '.join(sources)})"

    print_status_line(
        "ok",
        f"Proxy pool active: {label} · {manager.strategy} · retries={manager.max_retries} · {mode}",
    )
    return True


def _bounded_int(name: str, minimum: int, maximum: int):
    def check(value):
        return limits.check_int(name, value, minimum, maximum)

    check.__name__ = name
    return check


def _build_proxy_subparser() -> argparse.ArgumentParser:
    parser = ResearchNoirArgumentParser(
        prog="doxxx proxy",
        description="Manage your saved doxxx proxy pool (~/.config/doxxx/proxies.txt).",
        examples=[
            ("doxxx proxy fetch --limit 25", "Fetch, TLS-validate and save public starter proxies"),
            ("doxxx proxy add proxies.txt --test --prune", "Import a private list, test it, keep the live ones"),
            ("doxxx proxy test --prune", "Re-test the saved pool, drop dead proxies"),
            ("doxxx proxy list", "Show the saved pool (credentials masked)"),
        ],
    )
    sub = parser.add_subparsers(dest="action", title="commands")

    add_p = sub.add_parser(
        "add",
        show_banner=False,
        help="Add proxy URL(s), host:port:user:pass entries, or import a proxy file",
    )
    add_p.add_argument(
        "entries",
        nargs="+",
        help="Proxy URLs, host:port[:user:pass], or path(s) to proxy list files",
    )
    add_p.add_argument(
        "--test",
        action="store_true",
        help="Validate the saved pool immediately after adding",
    )
    add_p.add_argument(
        "--prune",
        action="store_true",
        help="With --test, remove unreachable proxies and sort fastest-first",
    )

    fetch_p = sub.add_parser(
        "fetch",
        show_banner=False,
        help="Fetch public starter proxies, TLS-validate them, and save the fastest working ones",
    )
    fetch_p.add_argument(
        "--protocol",
        choices=list(PROXY_FETCH_PROTOCOLS),
        default="all",
        help="Proxy protocol(s) to fetch: all (http+socks5), http, socks5, or socks4 (default: all)",
    )
    fetch_p.add_argument(
        "--limit",
        type=limits.arg_type(_bounded_int("limit", 1, 500)),
        default=25,
        help="Maximum number of fastest working proxies to keep (default: 25)",
    )
    fetch_p.add_argument(
        "--sample",
        type=limits.arg_type(_bounded_int("sample", 1, 2000)),
        default=150,
        help="Candidate proxies sampled from feeds to validate (default: 150)",
    )
    fetch_p.add_argument(
        "-t",
        "--timeout",
        type=limits.arg_type(limits.check_timeout),
        default=5.0,
        help="Per-proxy validation timeout in seconds (default: 5)",
    )
    fetch_p.add_argument(
        "--replace",
        action="store_true",
        help="Replace the saved pool instead of merging with existing saved proxies",
    )
    fetch_p.add_argument(
        "--no-save",
        action="store_true",
        help="Test and display results without writing to the saved pool",
    )

    sub.add_parser(show_banner=False, name="list", help="List saved proxies (credentials masked)")

    test_p = sub.add_parser(show_banner=False, name="test", help="Test reachability and latency of saved proxies")
    test_p.add_argument(
        "-P",
        "--proxy-file",
        type=str,
        default=None,
        help="Test a specific file instead of the saved pool",
    )
    test_p.add_argument(
        "-t",
        "--timeout",
        type=limits.arg_type(limits.check_timeout),
        default=5.0,
        help="Per-proxy validation timeout in seconds (default: 5)",
    )
    test_p.add_argument(
        "--prune",
        action="store_true",
        help="Rewrite the saved pool keeping only working proxies sorted fastest-first",
    )

    rm_p = sub.add_parser(show_banner=False, name="remove", help="Remove a proxy by 1-based index or substring match")
    rm_p.add_argument("selector", help="1-based index from 'doxxx proxy list' or host/substring")

    sub.add_parser(show_banner=False, name="clear", help="Remove all proxies from the saved pool")
    return parser


def run_proxy_subcommand(argv: Sequence[str]) -> int:
    """Execute ``doxxx proxy <action>`` and return an exit code."""
    parser = _build_proxy_subparser()
    args = parser.parse_args(list(argv))

    if not args.action:
        parser.print_help()
        return 0

    console = get_console()

    if args.action == "add":
        try:
            added, total = add_saved_proxies(args.entries)
        except Exception as e:
            print_status_line("error", f"Failed to add proxies: {e}")
            return 1
        path = get_saved_proxies_path()
        print_status_line(
            "ok",
            f"Added {added} proxy(s) ({total} total saved in {path}, mode 0600)",
        )
        if args.test:
            proxies = load_saved_proxies()
            results = validate_with_progress(proxies)
            render_proxy_test_table(results)
            if args.prune:
                alive = [
                    r.proxy
                    for r in sorted(
                        (x for x in results if x.ok),
                        key=lambda x: x.latency_ms if x.latency_ms is not None else float("inf"),
                    )
                ]
                save_proxies(alive)
                print_status_line("ok", f"Pruned pool to {len(alive)} working proxy(s)")
        return 0

    if args.action == "fetch":
        print_callout(
            "public proxy notice",
            f"[{FG}]Public proxies are untrusted and best-effort.[/{FG}]\n"
            f"[{MUTED}]Every candidate is TLS-tunnel checked before saving, so forged/dead proxies are dropped. "
            f"Fine for rate-limit workarounds, but use [/{MUTED}][bold {EMERALD}]--tor[/bold {EMERALD}]"
            f"[{MUTED}] or private/residential proxies for sensitive OPSEC.[/{MUTED}]",
            accent=AMBER,
        )
        print_status_line("info", f"Fetching public proxy feeds (protocol={args.protocol})...")
        report = fetch_public_proxies(
            protocol=args.protocol,
            sample=args.sample,
            timeout=max(float(args.timeout), 8.0),
        )
        if not report.candidates:
            print_status_line(
                "error",
                f"Could not fetch candidates from public feeds ({report.feeds_ok}/{report.feeds_total} reachable).",
            )
            return 1
        print_status_line(
            "info",
            f"Fetched {report.total_fetched:,} unique candidates from {report.feeds_ok}/{report.feeds_total} feeds · testing {len(report.candidates)}",
        )
        results = validate_with_progress(report.candidates, timeout=args.timeout)
        ok_results, summary = _summarize_validation(results)
        if not ok_results:
            print_status_line("error", f"No working TLS-capable proxies found ({summary})")
            return 1

        chosen = ok_results[: args.limit]
        render_proxy_test_table(chosen)
        if len(ok_results) > len(chosen):
            print_status_line(
                "info",
                f"Kept fastest {len(chosen)} of {len(ok_results)} working proxies (--limit {args.limit})",
            )

        if not args.no_save:
            chosen_urls = [r.proxy for r in chosen]
            if args.replace:
                path = save_proxies(chosen_urls)
                print_status_line(
                    "ok",
                    f"Replaced saved pool with {len(chosen_urls)} proxy(s) in {path} (use with --use-proxies)",
                )
            else:
                existing = load_saved_proxies()
                merged = parse_proxy_lines([*chosen_urls, *existing])
                added = len(merged) - len(existing)
                path = save_proxies(merged)
                print_status_line(
                    "ok",
                    f"Saved +{added} new proxy(s) ({len(merged)} total in {path}; use with --use-proxies)",
                )
        return 0

    if args.action == "list":
        path = get_saved_proxies_path()
        proxies = load_saved_proxies()
        if not proxies:
            print_status_line(
                "info",
                f"No saved proxies in {path}. Add with: doxxx proxy add http://host:port",
            )
            return 0
        table = Table(
            box=box.ROUNDED,
            border_style=BORDER,
            header_style=f"bold {FG}",
            padding=(0, 1),
        )
        table.add_column("#", style=DIM, justify="right")
        table.add_column("Proxy", style=FG)
        table.add_column("Scheme", style=MUTED)
        table.add_column("Auth", style=DIM)
        for idx, p in enumerate(proxies, start=1):
            auth_label = f"[{EMERALD}]yes[/{EMERALD}]" if _has_auth(p) else f"[{DIM}]no[/{DIM}]"
            table.add_row(str(idx), mask_proxy(p), proxy_scheme(p), auth_label)
        console.print()
        console.print(table)
        print_status_line("info", f"{len(proxies)} saved proxy(s) in {path} (use with --use-proxies)")
        return 0

    if args.action == "test":
        if args.proxy_file:
            try:
                with open(args.proxy_file, "r", encoding="utf-8") as f:
                    proxies = parse_proxy_lines(f)
            except Exception as e:
                print_status_line("error", f"Could not read {args.proxy_file}: {e}")
                return 1
        else:
            proxies = load_saved_proxies()
        if not proxies:
            print_status_line("info", "No proxies to test. Add some with: doxxx proxy add <proxy_or_file>")
            return 0
        results = validate_with_progress(proxies, timeout=args.timeout)
        render_proxy_test_table(results)
        if args.prune and not args.proxy_file:
            alive = [
                r.proxy
                for r in sorted(
                    (x for x in results if x.ok),
                    key=lambda x: x.latency_ms if x.latency_ms is not None else float("inf"),
                )
            ]
            save_proxies(alive)
            print_status_line("ok", f"Saved {len(alive)} working proxy(s) sorted fastest-first")
        elif args.prune and args.proxy_file:
            print_status_line("warn", "--prune only modifies the saved pool (ignored with -P)")
        return 0 if any(r.ok for r in results) else 1

    if args.action == "remove":
        proxies = load_saved_proxies()
        if not proxies:
            print_status_line("info", "Saved proxy pool is already empty.")
            return 0
        sel = args.selector.strip()
        if sel.isdigit():
            idx = int(sel) - 1
            if 0 <= idx < len(proxies):
                removed = proxies.pop(idx)
                save_proxies(proxies)
                print_status_line("ok", f"Removed {mask_proxy(removed)} ({len(proxies)} remaining)")
                return 0
            print_status_line("error", f"Index {sel} out of range (1..{len(proxies)})")
            return 1
        kept = [p for p in proxies if sel not in p and sel not in mask_proxy(p)]
        removed_n = len(proxies) - len(kept)
        if removed_n == 0:
            print_status_line("warn", f"No saved proxy matched {sel!r}")
            return 1
        save_proxies(kept)
        print_status_line("ok", f"Removed {removed_n} proxy(s) ({len(kept)} remaining)")
        return 0

    if args.action == "clear":
        removed_n = clear_saved_proxies()
        print_status_line("ok", f"Cleared {removed_n} saved proxy(s)")
        return 0

    parser.print_help()
    return 0


__all__ = [
    "PROXY_STRATEGIES",
    "configure_scan_proxies",
    "render_proxy_test_table",
    "run_proxy_subcommand",
    "validate_with_progress",
]
