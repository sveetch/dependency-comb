import json
import logging
from pathlib import Path
from shutil import rmtree

from ..analyzer import RequirementsAnalyzer
from ..compat.click_support import click, richclick_only
from ..defaults import (
    API_CHUNK,
    API_PAUSE,
    API_TIMEOUT,
    CACHE_EXPIRE,
    CACHE_RELATIVE_FILEPATH,
)
from ..exceptions import DependencyCombError, FormatterEmptyContentError
from ..formatting import DEFAULT_FORMAT, AVAILABLE_FORMATS, output_formatted_content
from ..loaders.configuration import ConfigLoader
from .. import __pkgname__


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
    default=API_CHUNK,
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
    default=API_PAUSE,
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
    default=API_TIMEOUT,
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
    "--no-failures",
    is_flag=True,
    help=(
        "Include requirement analyze failures in a different table. "
        "[default: enabled]"
    ),
    **richclick_only(panel="Output"),
)
@click.option(
    "--no-duplicates",
    is_flag=True,
    help=(
        "Include requirement analyze duplicates in a different table. "
        "[default: enabled]"
    ),
    **richclick_only(panel="Output"),
)
@click.option(
    "--cache-path",
    type=click.Path(
        file_okay=True,
        dir_okay=False,
        path_type=Path,
        resolve_path=False,
    ),
    default=CACHE_RELATIVE_FILEPATH,
    required=False,
    metavar="FILEPATH",
    help=(
        "The file path where to write cached requests. Relative path will be resolved "
        "relatively to the current directory but '~' character can be used to resolve "
        "from user directory."
    ),
    show_default=True,
    **richclick_only(panel="Cache"),
)
@click.option(
    "--cache-expire",
    type=click.INT,
    default=CACHE_EXPIRE,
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
@click.option(
    "--conf",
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
        "Explicit path to a TOML file with configuration for report options. If not "
        "given, Comb will try to discover a valid configuration file starting from "
        "current directory up to the user directory."
    ),
    show_default=True,
    **richclick_only(panel="Configuration"),
)
@click.option(
    "--no-conf-discovery",
    is_flag=True,
    help=(
        "Disable discovery of configuration file. Only the explicit one from '--conf'"
        "will be loaded if given."
    ),
    **richclick_only(panel="Configuration"),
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

    # Starting config with initial values (either from defaults or options)
    conf_loader = ConfigLoader(
        environment=(
            json.loads(parameters["env"].read_text())
            if parameters["env"]
            else {}
        ),
        api_chunk=parameters["chunk"] or None,
        api_pause=parameters["pause"] or None,
        api_timeout=parameters["timeout"] or None,
        # Cache opts
        cache_path=parameters["cache_path"],
        disabled_cache=parameters["no_cache"],
        cache_expire=parameters["cache_expire"],
        # Save opts
        savedir=parameters["savedir"],
        # Formatter opts
        formatter=parameters["format"],
        disabled_failures=parameters["no_failures"],
        disabled_duplicates=parameters["no_duplicates"],
    )

    config = conf_loader.discover(
        conf=parameters["conf"],
        no_discovery=parameters["no_conf_discovery"]
    )

    # Find the source path and its basepath
    requirements_path = None
    if parameters["source"].name == "<stdin>":
        # Since stdin cannot have a basepath like a file we assume it is the current
        # directory
        basepath = Path.cwd()
    else:
        requirements_path = Path(parameters["source"].name).resolve()
        # Resolve basepath from file parent directory
        basepath = requirements_path.parent.resolve()

    # Manage cache filepath
    if not config.disabled_cache:
        logger.debug("Cache file: {}".format(config.cache_path))
        # Clean existing cache if required to
        if parameters["clean_cache"] and config.cache_path.exists():
            logger.debug("Cleaning existing cache file")
            config.cache_path.unlink(missing_ok=True)

    else:
        logger.debug("Cache is disabled")
        config.cache_path = None
        if parameters["clean_cache"]:
            logger.debug("Cache can not be cleaned if it is disabled")

    # Manage request save directory
    if config.savedir:
        logger.debug("Save directory: {}".format(config.savedir))

        # Clean existing save directory if required to
        if parameters["clean_save"] and config.savedir.exists():
            logger.debug("Cleaning existing save directory")
            rmtree(config.savedir)

        if not config.savedir.exists():
            config.savedir.mkdir(parents=True)
    else:
        logger.debug("Save is disabled")
        if parameters["clean_save"]:
            logger.debug("Save can not be cleaned if it is disabled")

    # Analyze requirements
    try:
        analyzer = RequirementsAnalyzer(
            savedir=config.savedir,
            api_chunk=config.api_chunk,
            api_pause=config.api_pause,
            api_timeout=config.api_timeout,
            cache_path=config.cache_path,
            cache_expire=config.cache_expire,
        )
        packages = analyzer.inspect(
            source,
            path=requirements_path,
            environment=config.environment,
            strict=False,
            basepath=basepath,
        )
    except DependencyCombError as e:
        logger.critical(e)
        raise click.Abort()

    # Output formatted content depending format and output method
    try:
        output_formatted_content(
            config.formatter,
            packages,
            destination=parameters["destination"],
            statistics=analyzer.statistics,
            with_failures=not config.disabled_failures,
            with_duplicates=not config.disabled_duplicates,
        )
    except FormatterEmptyContentError as e:
        click.echo(str(e))
        raise click.Abort()

    if parameters["destination"]:
        logger.info("Report written to: {}".format(parameters["destination"]))
