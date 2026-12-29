import datetime
import logging
import os

from pathlib import Path

from .exceptions import RequirementsParserError
from .models import PackageRequirement
from . import __pkgname__


logger = logging.getLogger(__pkgname__)


class RequirementsParser:
    """
    Parse a 'Requirement file' to resolve each lines as a ``PackageRequirement`` object.

    Keyword Arguments:
        now_date (datetime): A datetime to set instead of default ``datetime.now()``.
            This datetime is used to compute the delta time between release and current
            date. When analyzer is used in conjunction of a formatter, the corresponding
            analyzer attribute should be passed to formatter to ensure they are working
            with the exact same date.

    .. Note::
        Multiline for a requirement directive is not supported.
    """
    def __init__(self, *args, **kwargs):
        self.package_registry = {}
        self.now_date = kwargs.pop("now_date", None) or datetime.datetime.now()

    def get_inclusion_path(self, line, basepath):
        """
        Find the requirement file to include its content from an inclusion directive.

        Arguments:
            line (string): Inclusion source line to resolve as a path.
            basepath (Path): Basepath where the source line comes from. This is used
                to resolve inclusion path.

        Raises:
            RequirementsParserError: If resolved path does not exists. This is commonly
                either for is badly resolved (because of a wrong basepath) or if
                resolved path does not exists.

        Returns:
            Path: The file path to read for inclusion content.
        """
        parts = line.split()

        # If there is an inclusion argument but without a following path, we just
        # ignore the inclusion line
        if len(parts) < 2:
            return None

        if not Path(parts[1]).is_absolute():
            requirement_path = basepath / Path(parts[1])
        else:
            requirement_path = Path(parts[1])

        if not requirement_path.exists():
            raise RequirementsParserError(
                "Unable to find included source: {}".format(requirement_path)
            )

        return requirement_path.resolve()

    def manage_include(self, store, line, basepath, crumb, breadcrumbs=None,
                       environment=None):
        """
        Parse include directive to process its lines.

        Arguments:
            store (list): List where to store included requirements.
            line (string): Content line of the inclusion directive.
            basepath (Path): A directory path where to search for requirement
                inclusions (directive ``-r foo.txt``) from requirements file.
            crumb (Path): Path of the file where the content line comes from. It may
                be null if content line comes from a direct string.

        Keyword Arguments:
            breadcrumbs (list): A list of Path objects for parent files when content is
                coming from a requirement file. This is used to avoid circular reference
                with included requirement files.
            environment (dict): Environment variables as defined from
                `PEP 508 <https://peps.python.org/pep-0508/>` to use for marker
                evaluations on parsed requirement items.
        """
        # Resolve inclusion path, given basepath is the current processed requirement
        # file if there is one (not from a direct string)
        inclusion_path = self.get_inclusion_path(
            line,
            crumb.parent if crumb else basepath
        )

        if inclusion_path:
            if inclusion_path in breadcrumbs:
                msg = (
                    "File '{current}' try to include the parent file "
                    "'{include}' that would lead to a circular reference."
                )
                raise RequirementsParserError(
                    msg.format(
                        current=os.path.relpath(crumb, start=basepath),
                        include=os.path.relpath(inclusion_path, start=basepath),
                    )
                )

            # Append resolved included requirement files
            store.extend(
                self.parse_recursive_lines(
                    inclusion_path.read_text(),
                    breadcrumbs=breadcrumbs.copy() + [inclusion_path],
                    environment=environment,
                    basepath=basepath
                )
            )

    def manage_duplicate(self, package):
        """
        Find if given package has already been registered and update it if needed.

        Arguments:
            package (PackageRequirement):

        Raises:
            RequirementsParserError: In case of conflict with specifier.

        Returns:
            boolean: Returns True if package is a duplicate of a previously parsed one
            else False. A duplicate package is ignored from collection but may alter
            the initial package specifier.
        """
        if package.name not in self.package_registry:
            self.package_registry[package.name] = package
            return False
        else:
            origin_prefix = ""
            if package.origin:
                origin_prefix = "From '{}': ".format(package.origin)

            # Log duplicate occurence
            msg = origin_prefix + (
                "Duplicate requirement for '{name}' found at line {lineno}."
            )
            logger.debug(msg.format(lineno=package.lineno, name=package.name))

            # Combine initial occurence with current requirement specifier
            combined_specifier = (
                self.package_registry[package.name].specifier & package.specifier
            )

            if combined_specifier.is_unsatisfiable():
                # If unsatisfiable it is a conflict error
                msg = origin_prefix + (
                    "A duplicate requirement for '{name}' at line {lineno} requires a "
                    "version '{current}' in conflict with initial requirement "
                    "version '{initial}'."
                )
                raise RequirementsParserError(
                    msg.format(
                        lineno=package.lineno,
                        name=package.name,
                        current=package.specifier,
                        initial=self.package_registry[package.name].specifier,
                    )
                )
            else:
                # If satisfiable, set duplicate status and update initial occurence
                # specifier
                package.status = "duplicated"
                self.package_registry[package.name].specifier = combined_specifier

            return True

    def parse_recursive_lines(self, content, breadcrumbs=None, environment=None,
                              basepath=None):
        """
        Recursively parse requirement lines to store them as PackageRequirement objects.

        Inclusion directive are resolved and replaced with their requirements if
        basepath is given. Commentaries and empty lines (starting with ``#``) are
        directly filtered out at this stage.

        Arguments:
            content (string): Requirement lines to parse, possibly with included
                requirement files.

        Keyword Arguments:
            breadcrumbs (list): A list of Path objects for parent files when content is
                coming from a requirement file. This is used to avoid circular reference
                with included requirement files.
            environment (dict): Environment variables as defined from
                `PEP 508 <https://peps.python.org/pep-0508/>` to use for marker
                evaluations on parsed requirement items.
            basepath (Path): A directory path where to search for requirement
                inclusions (directive ``-r foo.txt``) from requirements file. If not
                given inclusions will be ignored and PackageRequirement will assume
                them as an unsupported argument. This should always be given for
                content file.

        Returns:
            list: List of PackageRequirement objects for all involved requirements.
        """
        breadcrumbs = [] if breadcrumbs is None else breadcrumbs
        # The path of requirements source we are currently parsing, it may be None when
        # current requirements source is a string (like from standard input)
        crumb = breadcrumbs[-1] if breadcrumbs else None

        resolved = []
        for lineno, line in enumerate(content.splitlines(), start=1):
            # Build origin according to crumb and basepath
            origin = crumb if crumb else None
            if origin and basepath:
                origin = Path(os.path.relpath(origin, start=basepath))

            # Ignore empty lines and comment lines
            if not line.strip() or line.strip().startswith("#"):
                continue

            # Inclusion directive to resolve
            elif basepath and line.strip().startswith("-r "):
                self.manage_include(
                    resolved,
                    line,
                    basepath,
                    crumb,
                    breadcrumbs=breadcrumbs,
                    environment=environment,
                )

            # Everything else (valid, invalid, unsupported, etc..), package parser
            # will process it
            else:
                # Create package requirement object from parsed line
                package = PackageRequirement(
                    line.strip(),
                    origin=origin,
                    lineno=lineno,
                    environment=environment,
                    processed_on=self.now_date,
                )

                # Evaluate possible duplicate requirement
                if package.status == "parsed":
                    self.manage_duplicate(package)

                # Store package
                resolved.append(package)

        return resolved

    def parse_requirements(self, content, path=None, environment=None, basepath=None):
        """
        Load content as requirements.

        Arguments:
            content (string or Path): Content to load. Either a string for a content
                to parse or a Path object to open and read as a content to parse. If
                it is a string, the ``path`` argument should be given with the source
                path as it is used to avoid circular reference if there are included
                requirements.

        Keyword Arguments:
            path (Path): Source content file path. If ``content`` was a Path object,
                this argument value is ignored and content path is adopted instead.
            environment (dict): Environment variables as defined from
                `PEP 508 <https://peps.python.org/pep-0508/>` to use for marker
                evaluations on parsed requirement items.
            basepath (Path): A directory path where to search for requirement
                inclusions (directive ``-r foo.txt``) from requirements file. If not
                given, all inclusions will be ignored and PackageRequirement will assume
                it as an unsupported argument.

        Returns:
            tuple: The resolved basepath and a list of PackageRequirement objects for
            all parsed requirements.
        """
        if isinstance(content, Path):
            path = content
            content = path.read_text()

        if path and not basepath:
            basepath = path.parent

        # Reset registry
        self.package_registry = {}

        return basepath, self.parse_recursive_lines(
            content,
            breadcrumbs=[path] if path else [],
            environment=environment,
            basepath=basepath
        )
