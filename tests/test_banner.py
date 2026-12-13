from pathlib import Path

from rich.console import Console

from doxxx.cli.banner import (
    count_modules,
    print_banner,
    print_full_banner,
    route_label,
)


def _render(fn, width, **kwargs) -> str:
    console = Console(width=width, record=True, force_terminal=False, color_system=None)
    fn(console=console, **kwargs)
    return console.export_text()


def test_count_modules_skips_init_and_missing_dirs(tmp_path: Path):
    for rel in ("user_scan/dev/github.py", "user_scan/dev/gitlab.py",
                "email_scan/social/x.py", "user_scan/dev/__init__.py"):
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("")
    (tmp_path / "user_scan" / "__pycache__").mkdir()
    assert count_modules(tmp_path) == (3, 2)


def test_count_modules_real_tree_is_nonzero():
    modules, categories = count_modules()
    assert modules > 100 and categories > 10


def test_route_label():
    assert route_label(tor=True, proxy_count=1) == ("tor", True)
    assert route_label(tor=False, proxy_count=5) == ("proxy ×5", True)
    assert route_label(tor=False, proxy_count=0) == ("direct", False)


def test_full_banner_has_plug_and_fits_80_cols():
    out = _render(print_full_banner, 80)
    assert "██" in out
    assert "legit{biz} —research" in out
    assert "research.legitbiz.xyz" in out
    assert "we find it before they do." in out
    assert "better memory than your ex" in out
    assert all(len(line) <= 80 for line in out.splitlines())


def test_full_banner_falls_back_to_compact_when_narrow():
    out = _render(print_full_banner, 50)
    assert "██" not in out
    assert "doxxx" in out


def test_compact_banner_is_one_line_with_route():
    out = _render(print_banner, 100, route=("direct", False))
    lines = [line for line in out.splitlines() if line.strip()]
    assert len(lines) == 1
    assert "route: direct" in lines[0]
    assert "legit{biz} —research" in lines[0]
