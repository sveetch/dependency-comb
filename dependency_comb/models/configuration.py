import json
from dataclasses import (
    dataclass,
    field as dataclasses_field,
    fields as dataclasses_fields,
)
from pathlib import Path
from typing import ClassVar, Union

from ..defaults import (
    API_CHUNK,
    API_PAUSE,
    API_TIMEOUT,
    CACHE_EXPIRE,
    CACHE_RELATIVE_FILEPATH,
)
from ..exceptions import ConfigLoaderError

from .mixins.export import ExportMixin


@dataclass
class ProjectConfiguration(ExportMixin):
    """
    Model object to hold user configuration.

    Keyword Arguments:
        origin (pathlib.Path): Filled with the path of loaded configuration file if
            given when loading.
        environment (dict or Path): Project environment data to use when processing
            requirements.
        api_chunk (int): Requirement length of a chunk.
        api_pause (int): Pause time in seconds between chunks processing.
        api_timeout (int): Timeout of API requests in seconds.
        formatter (str): Name of report formatter.
        disabled_failures (bool): To disable displaying 'failures' table in report.
        disabled_duplicates (bool): To disable displaying 'duplicates' table in report.
        cache_path (Path or str): Path where to create the cache file.
        cache_expire (int): Cache expiration time in seconds.
        disabled_cache (bool): To disable cache usage.
        savedir (Path): Path to the directory that will contains requests saves.
        allowed_distribution_formats (list): List of allowed distribution format names.
    """
    origin: Path = None

    environment: Union[dict, Path] = dataclasses_field(default_factory=dict)

    api_chunk: int = API_CHUNK
    api_pause: int = API_PAUSE
    api_timeout: int = API_TIMEOUT

    formatter: str = "rich"
    disabled_failures: bool = False
    disabled_duplicates: bool = False

    cache_path: Union[Path, str] = CACHE_RELATIVE_FILEPATH
    cache_expire: int = CACHE_EXPIRE
    disabled_cache: bool = False

    savedir: Path = None

    # TODO: Does not seem accurate to include this (it is a non exposed analyzer option)
    allowed_distribution_formats: list[str] = dataclasses_field(default_factory=list)

    ALLOWED_LOADED_FIELDS: ClassVar[tuple[str]] = (
        "environment",
        "api_chunk",
        "api_pause",
        "api_timeout",
        "formatter",
        "disabled_failures",
        "disabled_duplicates",
        "cache_path",
        "cache_expire",
        "disabled_cache",
        "savedir",
        "allowed_distribution_formats",
    )

    def __post_init__(self):
        self.environment = self.parse_environment(self.environment)
        self.cache_path = self.parse_cache_path(self.cache_path)

    def parse_cache_path(self, source):
        """
        Resolve 'cache_path' value to an absolute Path object.

        Arguments:
            source (string or Path): Value to make absolute (if not already absolute).

        Returns:
            Path: Resolved absolute path. Either from user directory (if leading '~'
            character) else from current directory. Finally the path is resolved.

        """
        if not source:
            return None

        value = source

        # Convert path given as a string
        if isinstance(value, str):
            value = Path(value)

        if not value.is_absolute():
            if str(value).startswith("~"):
                value = value.expanduser()
            else:
                value = Path.cwd() / value

        return value.resolve()

    def parse_environment(self, source):
        """
        Parse 'environment' value to possibly open source path as a JSON and ensure it
        is a dictionnary.

        Arguments:
            source (string or Path): Value to resolve as the environment dictionnary.

        Returns:
            dict: Loaded dict.
        """
        value = source

        if isinstance(source, Path):
            if not Path(source).exists():
                raise ConfigLoaderError(
                    "Value for option 'environment' is not a valid path."
                )

            value = json.loads(source.read_text())

        elif isinstance(source, str):
            if not Path(source).exists():
                raise ConfigLoaderError(
                    "Value for option 'environment' is not a valid path."
                )

            value = json.loads(Path(source).read_text())

        # Finally ensure we have a dict
        if value and not isinstance(value, dict):
            raise ConfigLoaderError(
                "Resolved 'environment' is not a Python dictionnary."
            )

        return value

    def load(self, data, origin=None):
        """
        Load given data as options.

        Loaded options will override the ones that may have been already set on this
        object when initialized.

        Arguments:
            data (dict): Data to load.

        Keyword Arguments:
            origin (Path): Path of loaded source to set as the origin.
        """
        loaded = set()

        for f in dataclasses_fields(self):
            # Only process the allowed fields with a different value
            if (
                f.name in self.ALLOWED_LOADED_FIELDS
                and f.name in data
                and data[f.name] != getattr(self, f.name)
            ):
                if f.name == "environment":
                    setattr(self, f.name, self.parse_environment(data[f.name]))
                elif f.name == "cache_path":
                    setattr(self, f.name, self.parse_cache_path(data[f.name]))
                else:
                    setattr(self, f.name, data[f.name])

                loaded.add(f.name)

        if origin:
            self.origin = origin
            loaded.add("origin")

        return loaded
