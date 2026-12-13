"""Probe the people-search phone modules and show which markers each page hits.

Use it to check FOUND_MARKERS / NOT_FOUND_MARKERS against real pages:

  # unlisted direction, no personal data: 555-0100..0199 is reserved fictional
  python scripts/people_search_probe.py +12125550143

  # listed direction: probe a number you own and expect to be listed
  python scripts/people_search_probe.py +1XXXXXXXXXX --save docs/local/people_search

Prints, per site: HTTP status, whether a bot challenge was served, which
not-found and found markers matched, and the module's verdict. ``--save``
writes the raw HTML so markers can be refined; keep it under ``docs/local/``
(git-ignored) because listing pages contain personal data.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from doxxx.core.impersonate import impersonate_request_async  # noqa: E402
from doxxx.core.phone_exposure import CHALLENGE_MARKERS, parse_nanp_parts  # noqa: E402

PKG = "doxxx.phone_scan.people_search"
SITES = sorted(p.stem for p in (REPO / "doxxx/phone_scan/people_search").glob("*.py") if p.stem != "__init__")


async def probe(site: str, parts: tuple[str, str, str], save: Path | None) -> dict:
    mod = importlib.import_module(f"{PKG}.{site}")
    url = mod._listing_url(*parts)
    row: dict = {"site": site, "url": url}
    try:
        r = await impersonate_request_async(url, allow_redirects=False)
    except Exception as e:  # noqa: BLE001
        row["error"] = repr(e)[:120]
        return row
    body = (r.text or "").lower()
    row["status"] = r.status_code
    row["challenge"] = r.status_code in (403, 429, 503) or any(m in body for m in CHALLENGE_MARKERS)
    row["not_found_hits"] = [m for m in mod.NOT_FOUND_MARKERS if m.lower() in body]
    row["found_hits"] = [m for m in mod.FOUND_MARKERS if m.lower() in body]
    if save:
        save.mkdir(parents=True, exist_ok=True)
        (save / f"{site}.html").write_text(r.text or "", encoding="utf-8")
    return row


async def main_async(phone: str, save: Path | None) -> list[dict]:
    parts = parse_nanp_parts(phone)
    if not parts:
        raise SystemExit("US/CA numbers only")
    return list(await asyncio.gather(*(probe(s, parts, save) for s in SITES)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("phone")
    ap.add_argument("--save", type=Path, help="write raw HTML here (use docs/local/...)")
    args = ap.parse_args()
    rows = asyncio.run(main_async(args.phone, args.save))
    for r in rows:
        if "error" in r:
            print(f"{r['site']:<24} ERROR {r['error']}")
            continue
        verdict = (
            "challenge" if r["challenge"]
            else "not-found" if r["not_found_hits"]
            else "LISTED" if r["found_hits"]
            else "unrecognized"
        )
        print(
            f"{r['site']:<24} HTTP {r['status']:<4} {verdict:<13}"
            f" nf={r['not_found_hits']} found={r['found_hits']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
