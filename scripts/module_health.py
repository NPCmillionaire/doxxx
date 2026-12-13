"""Sweep scan modules live and report the ones that look broken.

Every username module is run against a freshly generated handle that cannot
exist; it should come back Not Found. Modules listed in
``scripts/module_health_known.json`` are also run against a handle known to
exist, which should come back Found. Email modules (silent ones only) get a
random address on a reserved ``.invalid`` domain.

Findings:
  false_positive  nonexistent target reported Found  -> detection is wrong
  false_negative  known account reported Not Found   -> detection is wrong
  error           module errored (dead site, bot wall, changed markup)

Candidates for ``abandoned/`` are modules that are wrong or erroring on two
consecutive sweeps; this script only reports, it never moves files.

usage:
  python scripts/module_health.py [--kind user|email|all] [--category dev]
                                  [--concurrency 40] [--timeout 15]
                                  [--json out.json] [--markdown out.md]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import string
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from doxxx.core import email_orchestrator, orchestrator  # noqa: E402
from doxxx.core.helpers import (  # noqa: E402
    ScanConfig,
    get_site_name,
    load_categories,
    load_modules,
    set_global_timeout,
)
from doxxx.core.result import Status  # noqa: E402

KNOWN_PATH = REPO / "scripts" / "module_health_known.json"


def _rand(n: int = 12) -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def _stem(module) -> str:
    return module.__name__.split(".")[-1]


async def _sweep(kind: str, category: str | None, concurrency: int, known: dict) -> list[dict]:
    is_email = kind == "email"
    cats = load_categories(is_email=is_email)
    if category:
        cats = {k: v for k, v in cats.items() if k == category}
    sem = asyncio.Semaphore(concurrency)
    cfg = ScanConfig()  # loud modules are skipped, never probed
    worker = email_orchestrator._async_worker if is_email else orchestrator._async_worker

    async def check(module, cat: str) -> dict:
        stem = _stem(module)
        bogus = f"dx{_rand()}@{_rand(8)}.invalid" if is_email else f"dx{_rand()}"
        row = {"kind": kind, "category": cat, "module": stem, "site": get_site_name(module)}
        res = await worker(module, bogus, sem, cfg, cat_override=cat.capitalize())
        if res.status == Status.SKIPPED:
            row["finding"] = "skipped"
            return row
        if res.status == Status.TAKEN:
            row.update(finding="false_positive", detail=f"nonexistent {bogus!r} reported Found")
            return row
        if res.status == Status.ERROR:
            row.update(finding="error", detail=str(res.reason)[:200])
            return row
        claimed = known.get(stem, {}).get("claimed") if not is_email else None
        if claimed:
            res2 = await worker(module, claimed, sem, cfg, cat_override=cat.capitalize())
            if res2.status == Status.AVAILABLE:
                row.update(finding="false_negative", detail=f"known {claimed!r} reported Not Found")
                return row
            if res2.status == Status.ERROR:
                row.update(finding="error", detail=f"known {claimed!r}: {str(res2.reason)[:180]}")
                return row
        row["finding"] = "ok"
        return row

    tasks = [check(m, cat) for cat, path in cats.items() for m in load_modules(path)]
    return list(await asyncio.gather(*tasks))


def _markdown(rows: list[dict], elapsed: float) -> str:
    counts = Counter(r["finding"] for r in rows)
    lines = [
        "# doxxx module health",
        "",
        f"{len(rows)} modules swept in {elapsed:.0f}s: "
        + ", ".join(f"**{counts[k]}** {k.replace('_', ' ')}" for k in
                    ("ok", "false_positive", "false_negative", "error", "skipped") if counts[k]),
        "",
    ]
    for finding, title in (
        ("false_positive", "False positives (nonexistent target reported Found)"),
        ("false_negative", "False negatives (known account reported Not Found)"),
        ("error", "Errors"),
    ):
        bad = sorted((r for r in rows if r["finding"] == finding), key=lambda r: (r["kind"], r["category"], r["module"]))
        if not bad:
            continue
        lines += [f"## {title} ({len(bad)})", "", "| kind | category | module | detail |", "| --- | --- | --- | --- |"]
        lines += [
            f"| {r['kind']} | {r['category']} | `{r['module']}` | {r.get('detail', '').replace('|', '/')} |"
            for r in bad
        ]
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--kind", choices=("user", "email", "all"), default="user")
    ap.add_argument("--category")
    ap.add_argument("--concurrency", type=int, default=40)
    ap.add_argument("--timeout", type=float, default=15.0)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--markdown", type=Path)
    ap.add_argument("--strict", action="store_true", help="exit 1 on any false positive/negative")
    args = ap.parse_args(argv)

    set_global_timeout(args.timeout)
    known = json.loads(KNOWN_PATH.read_text()) if KNOWN_PATH.exists() else {}
    kinds = ("user", "email") if args.kind == "all" else (args.kind,)

    started = time.monotonic()
    rows: list[dict] = []
    for kind in kinds:
        rows += asyncio.run(_sweep(kind, args.category, args.concurrency, known))
    elapsed = time.monotonic() - started

    report = _markdown(rows, elapsed)
    print(report)
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1))
    if args.markdown:
        args.markdown.write_text(report)

    wrong = sum(r["finding"] in ("false_positive", "false_negative") for r in rows)
    return 1 if args.strict and wrong else 0


if __name__ == "__main__":
    sys.exit(main())
