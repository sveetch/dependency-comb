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
        results = super().build_analyzed_table(items)

        if not results:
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

        for item in results:
            table.add_row(
                str(item["key"]),
                item["name"],
                "-" if not item["lateness"] else str(item["lateness"]),
                # self.get_release_label(
                #     item["resolved_version"],
                #     item["resolved_age"]
                # ),
                Group(
                    "[bold]" + str(item["resolved_version"]) + "[bold]",
                    item["resolved_age"],
                ),
                # self.get_release_label(
                #     item["latest_version"],
                #     item["latest_age"]
                # ),
                Group(
                    "[bold]" + str(item["latest_version"]) + "[bold]",
                    item["latest_age"]
                ),
                style=(
                    None
                    if not item["lateness"]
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
        results = super().build_duplicates_table(items)

        if not results:
            return None

        table = Table(
            "#",
            "Origin",
            "Name",
            "Version",
            "Source",
            box=box.MINIMAL_HEAVY_HEAD,
            show_lines=True,
        )

        for item in results:
            table.add_row(
                str(item["key"]),
                (
                    "<string>:{}".format(item["lineno"])
                    if not item["origin"]
                    else "{}:{}".format(item["origin"], item["lineno"])
                ),
                item["name"],
                str(item["specifier"] or "-"),
                item["source"],
            )

        return table

    def build_errors_table(self, items):
        """
        Build the information table for failed requirements analyze.

        Arguments:
            items (list): List of requirement dict. Given
                items could have any status despite not very useful for properly
                analyzed items.

        Returns:
            rich.table.Table: A Rich table object with failed requirement analyzes.
        """
        results = super().build_errors_table(items)

        if not results:
            return None

        table = Table(
            "#",
            "Source",
            "Status",
            "Resume",
            box=box.MINIMAL_HEAVY_HEAD,
            show_lines=True,
        )

        for item in results:
            table.add_row(
                str(item["key"]),
                item["source"],
                item["status"],
                item["resume"],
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
