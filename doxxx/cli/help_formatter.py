"""Research Noir Rich help renderer for doxxx CLI."""

from __future__ import annotations

import argparse
from typing import Any

from rich.table import Table
from rich.text import Text

from doxxx.cli.banner import print_full_banner
from doxxx.cli.theme import BORDER, DIM, EMERALD, FG, MUTED, get_console


def _format_option_strings(action: argparse.Action) -> str:
    parts = list(action.option_strings)
    if action.nargs != 0:
        metavar = action.metavar
        if metavar is None:
            if action.choices:
                metavar = "{" + ",".join(str(c) for c in action.choices) + "}"
            else:
                metavar = action.dest.upper()
        if isinstance(metavar, tuple):
            metavar = " ".join(metavar)
        if not parts:
            return metavar
        return f"{', '.join(parts)} {metavar}"
    return ", ".join(parts)


class ResearchNoirArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that renders --help in the legit{biz} Research Noir style.

    ``usage_line`` (``(command, rest)``) and ``examples`` override the usage row and
    examples footer; without them the usage comes from argparse and no examples
    are shown, so subcommand parsers render correctly too.
    """

    def __init__(
        self,
        *args: Any,
        usage_line: tuple[str, str] | None = None,
        examples: list[tuple[str, str]] | None = None,
        show_banner: bool = True,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.usage_line = usage_line
        self.examples = examples
        self.show_banner = show_banner

    def print_help(self, file: Any = None) -> None:
        if file is not None:
            super().print_help(file)
            return

        console = get_console()

        if self.show_banner:
            print_full_banner(console)

        if self.description:
            console.print(f"  [{MUTED}]{self.description}[/{MUTED}]")
            console.print()

        # Usage line
        usage = Text()
        usage.append("  usage  ", style=f"bold {DIM}")
        if self.usage_line is not None:
            command, rest = self.usage_line
        else:
            command = self.prog
            rest = self.format_usage().strip().removeprefix("usage:").strip()
            rest = " ".join(rest.removeprefix(self.prog).split())
        usage.append(f"{command} ", style=f"bold {EMERALD}")
        usage.append(rest, style=FG)
        console.print(usage)
        console.print()

        # Render argument groups
        for group in self._action_groups:
            actions = [
                a for a in group._group_actions if a.help is not argparse.SUPPRESS
            ]
            if not actions:
                continue

            title = (group.title or "options").lower()
            if title == "options":
                title = "general"

            sec = Text()
            sec.append("  ── ", style=BORDER)
            sec.append(title.upper(), style=f"bold {FG}")
            sec.append(" ", style=BORDER)
            console.print(sec)

            table = Table.grid(padding=(0, 2), expand=True)
            table.add_column(width=4)
            table.add_column(width=30, no_wrap=False)
            table.add_column(ratio=1)

            for action in actions:
                if isinstance(action, argparse._SubParsersAction):
                    rows = [(c.dest, c.help or "") for c in action._choices_actions]
                else:
                    rows = [(_format_option_strings(action), action.help or "")]
                for opt_str, help_text in rows:
                    table.add_row(
                        "",
                        Text(opt_str, style=f"bold {EMERALD}"),
                        Text(help_text.strip(), style=MUTED),
                    )

            console.print(table)
            console.print()

        if not self.examples:
            return

        # Quick examples footer
        ex_head = Text()
        ex_head.append("  ── ", style=BORDER)
        ex_head.append("EXAMPLES", style=f"bold {FG}")
        console.print(ex_head)

        examples = self.examples
        ex_table = Table.grid(padding=(0, 2))
        ex_table.add_column(width=46)
        ex_table.add_column()
        for cmd, desc in examples:
            ex_table.add_row(
                Text(f"    {cmd}", style=FG),
                Text(desc, style=DIM),
            )
        console.print(ex_table)
        console.print()


MAIN_USAGE_LINE = ("doxxx", "(TARGET | -u USER | -e EMAIL | -ph PHONE | -uf/-ef/-pf FILE) [options]")

MAIN_EXAMPLES: list[tuple[str, str]] = [
    ("doxxx -u johndoe", "Scan username across all platforms"),
    ("doxxx -e user@example.com -c dev", "Scan email across developer platforms"),
    ('doxxx -ph "+1 212 555 0143"', "Scan phone number info and exposure checks"),
    ('doxxx -ph "020 7946 0958" --region GB', "Scan national-format UK phone number"),
    ("doxxx -u johndoe --cross-scan", "Scan and recursively pivot on exposed links"),
    ("doxxx proxy add proxies.txt --test --prune", "Save, test, and prune a proxy pool"),
    ("doxxx -u johndoe --use-proxies", "Scan through your saved rotating proxy pool"),
    ("doxxx -u johndoe -f pdf -o dossier.pdf", "Export a Research Noir PDF dossier"),
]
