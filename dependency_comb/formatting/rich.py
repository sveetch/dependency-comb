from textwrap import TextWrapper

from rich import box
from rich.console import Console
from rich.padding import Padding
from rich.panel import Panel
from rich.table import Column, Table
from rich.console import Group
from rich.style import Style

from .base import BaseStringFormatter


class RichFormatter(BaseStringFormatter):
    """
    Format a requirements analyze to a report made with Rich library.
    """
    def build_analyzed_table(self, items):
        """
        Build the information table for properly analyzed requirements.

        Arguments:
            items (list): List of requirement dict. All
                given items should have a status "analyzed" else it would lead to
                unexpected results or even errors.

        Returns:
            rich.table.Table: A Rich table object with successful requirement analyzes.
        """
        if not items:
            return None

        table = Table(
            "#",
            "Name",
            Column(header="Lateness", justify="center"),
            "Current",
            "Latest",
            box=box.MINIMAL_HEAVY_HEAD,
            show_lines=True,
        )

        for i, item in enumerate(items, start=1):
            table.add_row(
                str(i),
                item.name,
                "-" if not item.lateness else str(len(item.lateness)),
                Group(
                    "[bold]" + str(item.resolved_version) + "[bold]",
                    item.get_timesince_resolved_release(),
                ),
                Group(
                    "[bold]" + str(item.highest_version) + "[bold]",
                    item.get_timesince_highest_release(),
                ),
                style=(
                    None
                    if not item.lateness
                    else Style(color="yellow")
                ),
            )

        return table

    def build_duplicates_table(self, items):
        """
        Build the information table for duplicated requirements.

        Arguments:
            items (list): List of requirement dict. Given
                items could have any status despite not very useful for properly
                analyzed items.

        Returns:
            rich.table.Table: A Rich table object with duplicated requirements.
        """
        if not items:
            return None

        wrapper = TextWrapper(width=40, max_lines=2, placeholder="")

        table = Table(
            "#",
            "Origin",
            "Name",
            "Version",
            "Source",
            box=box.MINIMAL_HEAVY_HEAD,
            show_lines=True,
        )

        for i, item in enumerate(items, start=1):
            table.add_row(
                str(i),
                wrapper.fill(
                    "<string>:{}".format(item.lineno)
                    if not item.origin
                    else "{}:{}".format(item.origin, item.lineno)
                ),
                item.name,
                str(item.specifier or "-"),
                wrapper.fill(item.source),
            )

        return table

    def build_failures_table(self, items):
        """
        Build the information table for failed requirements analyze.

        Arguments:
            items (list): List of requirement dict. Given
                items could have any status despite not very useful for properly
                analyzed items.

        Returns:
            rich.table.Table: A Rich table object with failed requirement analyzes.
        """
        if not items:
            return None

        wrapper = TextWrapper(width=40, max_lines=2, placeholder="")

        table = Table(
            "#",
            "Origin",
            "Source",
            "Status",
            "Resume",
            box=box.MINIMAL_HEAVY_HEAD,
            show_lines=True,
        )

        for i, item in enumerate(items, start=1):
            table.add_row(
                str(i),
                wrapper.fill(
                    "<string>:{}".format(item.lineno)
                    if not item.origin
                    else "{}:{}".format(item.origin, item.lineno)
                ),
                wrapper.fill(item.source),
                item.status,
                self.get_failure_resume(item),
            )

        return table

    def print(self, content, destination=None, with_failures=True,
              with_duplicates=True, **kwargs):
        """
        Print out the analyzed and possible failures

        Arguments:
            content (list): List of PackageRequirement objects as built from Analyzer.

        Keyword Arguments:
            destination (fileobject like): A fileobject where Rich will write its
                console output. Mostly used for testing.
            with_failures (boolean): To disable display of failures.
            with_duplicates (boolean): To enable display of duplicates.
        """
        results = self.build(
            content,
            with_failures=with_failures,
            with_duplicates=with_duplicates
        )

        console = Console(width=kwargs.get("width", 300), file=destination)
        group_items = []

        if results.analyzed:
            group_items.append(Padding("", (1, 2), expand=False))
            group_items.append(
                Panel(results.analyzed, title="[green]Analyzed[/green]", expand=False)
            )

        if results.failed:
            group_items.append(Padding("", (1, 2), expand=False))
            group_items.append(
                Panel(results.failed, title="[red]Failures[/red]", expand=False)
            )

        if results.duplicated:
            group_items.append(Padding("", (1, 2), expand=False))
            group_items.append(
                Panel(
                    results.duplicated,
                    title="[yellow]Duplicated[/yellow]",
                    expand=False
                )
            )

        panel_group = Group(*group_items)
        console.print(panel_group)

        return console

    def write(self, content, destination, with_failures=True, with_duplicates=True,
              **kwargs):
        """
        Write the analyzed and possibly failures into destination file.

        Arguments:
            content (list): List of PackageRequirement objects as built from Analyzer.

        Keyword Arguments:
            with_failures (boolean): To disable display of failures.
            with_duplicates (boolean): To enable display of duplicates.

        Return:
            Path: Path of created file.
        """
        self.print(
            content,
            destination=destination.open("w"),
            with_failures=with_failures,
            with_duplicates=with_duplicates,
            **kwargs
        )

        return destination
