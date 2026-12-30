from dataclasses import (
    dataclass,
    field as dataclasses_field,
    fields as dataclasses_fields,
)
from pathlib import Path
from typing import ClassVar

from ..defaults import (
    API_CHUNK,
    API_PAUSE,
    API_TIMEOUT,
    CACHE_EXPIRE,
    CACHE_RELATIVE_FILEPATH,
)

from .mixins.export import ExportMixin


@dataclass
class ProjectConfiguration(ExportMixin):
    """
    Model object to hold user configuration.

    Attributes:
        origin (pathlib.Path): Filled with the path of loaded configuration file. Will
            be empty if not configuration file has been loaded.
    """
    origin: Path = None

    environment: dict = dataclasses_field(default=dict)

    api_chunk: int = API_CHUNK
    api_pause: int = API_PAUSE
    api_timeout: int = API_TIMEOUT

    formatter: str = "rich"
    disabled_failures = False
    disabled_duplicates = False

    cache_path: Path = CACHE_RELATIVE_FILEPATH
    cache_expire: int = CACHE_EXPIRE
    no_cache = False

    savedir: Path = None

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
        "no_cache",
        "savedir",
        "allowed_distribution_formats",
    )

    def __post_init__(self):
        """
        TODO: Coerce str as Path for path fields
        """
        pass

    def load(self, data, origin=None):
        """
        Load given data as options.

        Loaded options will override the ones that may have been already set on this
        object init.

        Arguments:
            data (dict):

        Keyword Arguments:
            origin (Path):
        """
        loaded = set()

        for f in dataclasses_fields(self):
            if f.name in self.ALLOWED_LOADED_FIELDS and f.name in data:
                setattr(self, f.name, data[f.name])
                loaded.add(f.name)

        if origin:
            self.origin = origin
            loaded.add("origin")

        return loaded
