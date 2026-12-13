"""``-lu`` / ``-le`` / ``-lp`` / ``--list-email-domains`` output."""

from doxxx.cli.theme import BORDER, DIM, EMERALD, FG, ROSE, get_console
from doxxx.core.helpers import (
    EMAIL_DOMAIN_SCOPES,
    get_site_name,
    is_loud,
    load_categories,
    load_modules,
    load_phone_categories,
)

def print_email_domain_scopes() -> None:
    console = get_console()
    console.print(f"\n  [bold {FG}]Email domain scopes[/bold {FG}]")
    console.print(f"    [{EMERALD}]all[/{EMERALD}] [{DIM}]· every scope below[/{DIM}]")
    for scope, domains in sorted(EMAIL_DOMAIN_SCOPES.items()):
        console.print(f"    [{EMERALD}]{scope}[/{EMERALD}] [{DIM}]· {', '.join(domains)}[/{DIM}]")
    console.print()


def print_module_list(args) -> None:
    if args.list_phone:
        categories = load_phone_categories(args.no_nsfw)
        list_kind = "phone"
        scan_label = "Phone"
    elif args.list_email:
        categories = load_categories(True, args.no_nsfw)
        list_kind = "email"
        scan_label = "Email"
    else:
        categories = load_categories(False, args.no_nsfw)
        list_kind = "user"
        scan_label = "Username"
    sorted_cats = sorted(categories.items(), key=lambda x: x[0].lower())
    try:
        import math
        from rich.panel import Panel
        from rich.table import Table
        from rich import box

        console = get_console()
        num_grid_cols = 1 if console.width < 70 else (3 if console.width >= 140 else 2)

        cat_panels = []
        total_modules = 0

        for cat_name, cat_path in sorted_cats:
            modules = load_modules(cat_path)
            sorted_mods = sorted(modules, key=lambda m: get_site_name(m).lower())
            total = len(sorted_mods)
            total_modules += total

            # Small panels drop to one column when a name wouldn't fit (e.g.
            # Smartbackgroundchecks at 80 cols); large panels stay two-column and
            # ellipsize the rare long name rather than wrapping it under the bullet.
            panel_width = (console.width - (num_grid_cols - 1)) // num_grid_cols
            inner_width = panel_width - 4  # border + padding
            col_width = (inner_width - 1) // 2
            longest = max(
                (
                    len(get_site_name(m))
                    + 2
                    + (7 if is_loud(get_site_name(m), kind=list_kind) else 0)
                    for m in sorted_mods
                ),
                default=0,
            )
            num_internal_cols = 2 if total > 8 and (longest <= col_width or total > 24) else 1

            inner_table = Table.grid(expand=True, padding=(0, 1))
            for _ in range(num_internal_cols):
                inner_table.add_column(ratio=1, no_wrap=True, overflow="ellipsis")

            rows = math.ceil(total / num_internal_cols)
            for r in range(rows):
                row_cells = []
                for c in range(num_internal_cols):
                    idx = r + c * rows
                    if idx < total:
                        mod = sorted_mods[idx]
                        name = get_site_name(mod)
                        loud = f" [{ROSE}](loud)[/{ROSE}]" if is_loud(name, kind=list_kind) else ""
                        row_cells.append(f"[{DIM}]·[/{DIM}] [{FG}]{name}[/{FG}]{loud}")
                    else:
                        row_cells.append("")
                inner_table.add_row(*row_cells)

            p = Panel(
                inner_table,
                title=f"[bold {FG}]{cat_name.upper()}[/bold {FG}] [{EMERALD}]{total}[/{EMERALD}]",
                title_align="left",
                border_style=BORDER,
                box=box.ROUNDED,
                padding=(0, 1),
            )
            cat_panels.append(p)

        console.print(
            f"\n  [bold {EMERALD}]▄▄[/bold {EMERALD}] [bold {FG}]{scan_label} Modules[/bold {FG}] "
            f"[{DIM}]({total_modules} modules across {len(categories)} categories)[/{DIM}]\n"
        )

        grid = Table.grid(expand=True, padding=(0, 1))
        for _ in range(num_grid_cols):
            grid.add_column(ratio=1)

        for i in range(0, len(cat_panels), num_grid_cols):
            row_panels = [cat_panels[i + c] if i + c < len(cat_panels) else "" for c in range(num_grid_cols)]
            grid.add_row(*row_panels)

        console.print(grid)
        console.print()
    except ImportError:
        for cat_name, cat_path in sorted_cats:
            modules = load_modules(cat_path)
            sorted_mods = sorted(modules, key=lambda m: get_site_name(m).lower())
            print(f"\n── {cat_name.upper()} ──")
            for module in sorted_mods:
                name = get_site_name(module)
                loud = " (loud)" if is_loud(name, kind=list_kind) else ""
                print(f"  · {name}{loud}")
