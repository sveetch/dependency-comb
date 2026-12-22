from tabulate import tabulate
from textwrap import TextWrapper

from .base import BaseStringFormatter


class RestructuredTextFormatter(BaseStringFormatter):
    """
    Format a requirements analyze to a RestructuredText report.
    """
    def build_analyzed_table(self, items):
        """
        Build the information table for properly analyzed requirements.

        Arguments:
            items (list): List of requirement dict as returned from Analyzer. All
                given items should have a status "analyzed".

        Returns:
            string: An RestructuredText table built from given items.
        """
        if not items:
            return ""

        rows = [
            [
                i,
                item.name,
                "-" if not item.lateness else str(len(item.lateness)),
                "{}\n{}".format(
                    str(item.resolved_version),
                    item.get_timesince_resolved_release(),
                ),
                "{}\n{}".format(
                    str(item.highest_version),
                    item.get_timesince_highest_release(),
                ),
            ]
            for i, item in enumerate(items, start=1)
        ]

        head = "\n" + "Analyzed" + "\n" + ("*" * len("Analyzed")) + "\n\n"

        return head + str(tabulate(
            rows,
            tablefmt="grid",
            headers=[
                "#",
                "Name",
                "Lateness",
                "Current",
                "Latest",
            ],
            colalign=("left", "left", "center", "left", "left"),
        ))

    def build_duplicates_table(self, items):
        """
        Build the information table for duplicated requirements.

        Arguments:
            items (list): List of requirement dict as returned from Analyzer. All
                given items should have a status "duplicated".

        Returns:
            string: An RestructuredText table built from given items.
        """
        if not items:
            return ""

        wrapper = TextWrapper(width=40, max_lines=2, placeholder="")

        rows = [
            [
                i,
                wrapper.fill(
                    "<string>:{}".format(item.lineno)
                    if not item.origin
                    else "{}:{}".format(item.origin, item.lineno)
                ),
                item.name,
                item.specifier or "-",
                wrapper.fill(item.source),
            ]
            for i, item in enumerate(items, start=1)
        ]

        head = "\nDuplicated" + "\n" + ("*" * len("Duplicated")) + "\n\n"

        return head + str(tabulate(
            rows,
            tablefmt="grid",
            headers=["#", "Origin", "Name", "Version", "Source"],
            colalign=("left", "left", "center", "left"),
        ))

    def build_failures_table(self, items):
        """
        Build the information table for failed requirements analyze.

        Arguments:
            items (list): List of requirement dict as returned from Analyzer. Given
                items could have various status except 'analyzed' and 'duplicated'.

        Returns:
            string: A RestructuredText table built from given items.
        """
        if not items:
            return ""

        wrapper = TextWrapper(width=40, max_lines=2, placeholder="")

        rows = [
            [
                i,
                wrapper.fill(
                    "<string>:{}".format(item.lineno)
                    if not item.origin
                    else "{}:{}".format(item.origin, item.lineno)
                ),
                wrapper.fill(item.source),
                item.status,
                self.get_failure_resume(item),
            ]
            for i, item in enumerate(items, start=1)
        ]

        head = "\nFailures" + "\n" + ("*" * len("Failures")) + "\n\n"

        return head + str(tabulate(
            rows,
            tablefmt="grid",
            headers=[
                "#",
                "Origin",
                "Source",
                "Status",
                "Resume",
            ],
            colalign=("left", "left", "left", "left", "left"),
        ))
