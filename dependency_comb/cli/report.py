import json
import logging
from pathlib import Path

from ..analyzer import RequirementsAnalyzer
from ..compat.click_support import click
from ..exceptions import DependencyCombError, FormatterEmptyContentError
from ..formatting import DEFAULT_FORMAT, AVAILABLE_FORMATS, output_formatted_content
from .. import __pkgname__


@click.command()
@click.argument(
    "source",
    type=click.File(),
    default="requirements.txt",
    metavar="SOURCE",
)
@click.option(
    "--cachedir",
    type=click.Path(
        exists=False,
        file_okay=False,
        dir_okay=True,
        path_type=Path,
        resolve_path=True,
    ),
    default=None,
    metavar="DIRPATH",
    help=(
        "A directory where to look for API request cache. It is looked for cache file "
        "per package and if any, avoid any request for a package details. There is not "
        "any mechanic to invalidate or update cache except than to remove cache files. "
        "The given directory path will be created automatically if it does not "
        "exists yet."
    ),
)
@click.option(
    "--format",
    metavar="STRING",
    type=click.Choice(AVAILABLE_FORMATS.keys()),
    help="Output format can be: {}.".format(", ".join(AVAILABLE_FORMATS.keys())),
    default=DEFAULT_FORMAT,
    show_default=True,
)
@click.option(
    "--destination",
    type=click.Path(
        file_okay=True, dir_okay=False, resolve_path=False, path_type=Path,
    ),
    show_default=True,
    help=(
        "File path destination where to write report content. If not given "
        "the content will be sent to standard output."
    ),
)
@click.option(
    "--chunk",
    type=click.INT,
    default=20,
    show_default=True,
    help=(
        "Amount of requirements to process in a chunk. If zero, it means every "
        "requirements are processed in a single job without no pause."
    ),
)
@click.option(
    "--pause",
    type=click.INT,
    default=1,
    show_default=True,
    help=(
        "The time in second to pause before each chunk. If zero "
        "it means no pause. Prefer to disable chunk if you don't want any pause."
    ),
)
@click.option(
    "--timeout",
    type=click.INT,
    default=15,
    show_default=True,
    help=(
        "Timeout in seconds for API requests. Set it to 0 to disable timeout."
    ),
)
@click.option(
    "--env",
    type=click.Path(
        exists=True,
        file_okay=True,
        dir_okay=False,
        path_type=Path,
        resolve_path=True,
    ),
    default=None,
    required=False,
    metavar="FILEPATH",
    help=(
        "A JSON file for environment variables to consider. This will be "
        "used to resolve specifier markers. If analyzer does not receive any "
        "environment variable all specifier markers are ignored (so its requirement "
        "is always considered valid). These variables correspond to available Markers "
        "as defined in PEP 508: https://peps.python.org/pep-0508/"
    ),
    show_default=True,
)
@click.option(
    "--failures/--no-failures",
    is_flag=True,
    default=True,
    help=(
        "Include requirement analyze failures in a different table. "
        "[default: enabled]"
    ),
)
@click.option(
    "--duplicates/--no-duplicates",
    is_flag=True,
    default=True,
    help=(
        "Include requirement analyze duplicates in a different table. "
        "[default: enabled]"
    ),
)
@click.pass_context
def report_command(context, **parameters):
    """
    Analyze and report informations about requirements.

    \b
    The SOURCE argument is either:

    * A Requirement file to parse;

    * A character '-' that would mean to read source from standard input;
    """
    logger = logging.getLogger(__pkgname__)

    source = parameters["source"].read()
    # Analyzer opts
    cachedir = parameters["cachedir"]
    destination = parameters["destination"]
    environment = json.loads(parameters["env"].read_text()) if parameters["env"] else {}
    api_chunk = parameters["chunk"] or None
    api_pause = parameters["pause"] or None
    api_timeout = parameters["timeout"] or None
    # Formatter opts
    format_name = parameters["format"]
    with_failures = parameters["failures"]
    with_duplicates = parameters["duplicates"]

    # Find the source path and its basepath
    requirements_path = None
    if parameters["source"].name == "<stdin>":
        # Since stdin cannot have a basepath like a file we assume the current working
        # directory
        basepath = Path.cwd()
    else:
        requirements_path = Path(parameters["source"].name).resolve()
        # Resolve basepath from file parent directory
        basepath = requirements_path.parent.resolve()

    logger.debug("Cache directory: {}".format(cachedir))

    # Create cache directory if needed
    if cachedir and not cachedir.exists():
        cachedir.mkdir()

    # Analyze requirements
    try:
        analyzer = RequirementsAnalyzer(
            cachedir=cachedir,
            api_chunk=api_chunk,
            api_pause=api_pause,
            api_timeout=api_timeout,
        )
        packages = analyzer.inspect(
            source,
            path=requirements_path,
            environment=environment,
            strict=False,
            basepath=basepath,
        )
    except DependencyCombError as e:
        logger.critical(e)
        raise click.Abort()

    # Output formatted content depending format and output method
    try:
        output_formatted_content(
            format_name,
            packages,
            destination=destination,
            statistics=analyzer.statistics,
            with_failures=with_failures,
            with_duplicates=with_duplicates,
        )
    except FormatterEmptyContentError as e:
        click.echo(str(e))
        raise click.Abort()

    if destination:
        logger.info("Report written to: {}".format(destination))

    # Formatting consumes the analyzer iterator and finalizes the project status.
    if with_failures and analyzer.statistics["project"]["status"] == "critical":
        context.exit(1)
