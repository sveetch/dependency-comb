import json
import logging
from pathlib import Path
from shutil import rmtree

from ..analyzer import RequirementsAnalyzer
from ..compat.click_support import click, richclick_only
from ..exceptions import DependencyCombError, FormatterEmptyContentError
from ..formatting import DEFAULT_FORMAT, AVAILABLE_FORMATS, output_formatted_content
from .. import __pkgname__


# The default filepath for the cache file, relatively to user directory or current
# directory
DEFAULT_CACHE_FILEPATH = ".cache/comb-cache.sqlite"


@click.command()
@click.argument(
    "source",
    type=click.File(),
    default="requirements.txt",
    metavar="SOURCE",
    **richclick_only(panel="Required argument"),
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
    **richclick_only(panel="Analyze"),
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
    **richclick_only(panel="Analyze"),
)
@click.option(
    "--timeout",
    type=click.INT,
    default=15,
    show_default=True,
    help=(
        "Timeout in seconds for API requests. Set it to 0 to disable timeout."
    ),
    **richclick_only(panel="Analyze"),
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
    **richclick_only(panel="Analyze"),
)
@click.option(
    "--format",
    metavar="STRING",
    type=click.Choice(AVAILABLE_FORMATS.keys()),
    help="Output format can be: {}.".format(", ".join(AVAILABLE_FORMATS.keys())),
    default=DEFAULT_FORMAT,
    show_default=True,
    **richclick_only(panel="Output"),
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
    **richclick_only(panel="Output"),
)
@click.option(
    "--failures/--no-failures",
    is_flag=True,
    default=True,
    help=(
        "Include requirement analyze failures in a different table. "
        "[default: enabled]"
    ),
    **richclick_only(panel="Output"),
)
@click.option(
    "--duplicates/--no-duplicates",
    is_flag=True,
    default=True,
    help=(
        "Include requirement analyze duplicates in a different table. "
        "[default: enabled]"
    ),
    **richclick_only(panel="Output"),
)
@click.option(
    "--cache-filepath",
    type=click.Path(
        file_okay=True,
        dir_okay=False,
        path_type=Path,
        resolve_path=True,
    ),
    default=None,
    required=False,
    metavar="FILEPATH",
    help=(
        "The file path where to write cached requests. On default it will be "
        "'{}' relatively to the user directory (or "
        "the current directory if user directory can not be resolved)."
    ).format(DEFAULT_CACHE_FILEPATH),
    show_default=True,
    **richclick_only(panel="Cache"),
)
@click.option(
    "--cache-expire",
    type=click.INT,
    default=RequirementsAnalyzer.DEFAULT_CACHE_EXPIRE,
    show_default=True,
    help=(
        "Time in seconds for cache expiration on API request."
    ),
    **richclick_only(panel="Cache"),
)
@click.option(
    "--no-cache",
    is_flag=True,
    help=(
        "Disable usage of cache, on defaut the cache is enabled."
    ),
    **richclick_only(panel="Cache"),
)
@click.option(
    "--clean-cache",
    is_flag=True,
    help=(
        "Remove the cache file before starting process."
    ),
    **richclick_only(panel="Cache"),
)
@click.option(
    "--savedir",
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
    **richclick_only(panel="Save"),
)
@click.option(
    "--clean-save",
    is_flag=True,
    help=(
        "Remove all saved requests before starting process."
    ),
    **richclick_only(panel="Save"),
)
@click.pass_context
def report_command(*args, **parameters):
    """
    Analyze requirements and output a report.

    \b
    The SOURCE argument is either:

    * A Requirement file to parse;

    * A character '-' that would mean to read source from standard input;
    """
    logger = logging.getLogger(__pkgname__)

    source = parameters["source"].read()

    # Analyzer opts
    destination = parameters["destination"]
    environment = json.loads(parameters["env"].read_text()) if parameters["env"] else {}
    api_chunk = parameters["chunk"] or None
    api_pause = parameters["pause"] or None
    api_timeout = parameters["timeout"] or None

    # Cache opts
    cache_filepath = parameters["cache_filepath"]
    cache_disabled = parameters["no_cache"]
    cache_expire = parameters["cache_expire"]
    clean_cache = parameters["clean_cache"]

    # Save opts
    savedir = parameters["savedir"]
    clean_save = parameters["clean_save"]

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

    # Manage cache config if it is enabled
    if not cache_disabled:
        # Find the path of the cache file if not explicitely given
        if not cache_filepath:
            try:
                cache_filepath = Path.home() / ".cache/comb-cache.sqlite"
            except RuntimeError:
                cache_filepath = Path.cwd() / ".cache/comb-cache.sqlite"

            logger.debug("Cache file: {}".format(cache_filepath))
            # Clean existing cache if required to
            if clean_cache and cache_filepath.exists():
                logger.debug("Cleaning existing cache file")
                cache_filepath.unlink(missing_ok=True)

    else:
        logger.debug("Cache is disabled")
        cache_filepath = None
        if clean_cache:
            logger.debug("Cache can not be cleaned if it is disabled")

    # Manage request save config
    if savedir:
        logger.debug("Save directory: {}".format(savedir))

        # Clean existing save directory if required to
        if clean_save and savedir.exists():
            logger.debug("Cleaning existing save directory")
            rmtree(savedir)

        if not savedir.exists():
            savedir.mkdir()
    else:
        logger.debug("Save is disabled")
        if clean_save:
            logger.debug("Save can not be cleaned if it is disabled")

    # Analyze requirements
    try:
        analyzer = RequirementsAnalyzer(
            savedir=savedir,
            api_chunk=api_chunk,
            api_pause=api_pause,
            api_timeout=api_timeout,
            cache_path=cache_filepath,
            cache_expire=cache_expire,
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
