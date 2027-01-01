import logging
from pathlib import Path

from ..compat.toml_support import tomllib
from ..defaults import (
    CONFIG_PROJECT_FILENAME,
    CONFIG_SECTION_PATH,
    CONFIG_TOML_SECTION,
    CONFIG_USER_FILENAME,
)
from ..exceptions import ConfigLoaderError, ConfigLoaderInvalid
from ..models import ProjectConfiguration
from .. import __pkgname__


logger = logging.getLogger(__pkgname__)


class ConfigLoader:
    """
    This loader try to discover a valid TOML file for a Comb configuration.

    It manager either a project configuration (named  from setting
    ``CONFIG_PROJECT_FILENAME``) or an user configuration (named  from setting
    ``CONFIG_USER_FILENAME``).

    Arguments:
        **kwargs: All initial options to set when ProjectConfiguration is initialized.
    """
    def __init__(self, *args, **kwargs):
        self.initial_options = kwargs

    def get_object(self):
        return ProjectConfiguration(**self.initial_options)

    def parse(self, path):
        """
        Parse given file and load it as a ProjectConfiguration object.

        Arguments:
            path (Path): Path of TOML file to parse.

        Returns:
            ProjectConfiguration: Configuration object filled with loaded options from
                parsed file.
        """
        logger.debug("Trying to parse TOML config: {}".format(path))

        try:
            data = tomllib.loads(path.read_text())
        except tomllib.TOMLDecodeError as e:
            raise ConfigLoaderError("Invalid TOML format: {}".format(str(e)))

        # Ensure load file have required structure
        if (
            CONFIG_SECTION_PATH[0] in data
            and CONFIG_SECTION_PATH[1] in data[CONFIG_SECTION_PATH[0]]
        ):
            options = data[CONFIG_SECTION_PATH[0]][CONFIG_SECTION_PATH[1]]
            config = self.get_object()
            config.load(options, origin=path)

            return config

        # Invalid file is an error
        else:
            msg = "Found configuration does not include the required section '{}': {}"
            raise ConfigLoaderInvalid(msg.format(CONFIG_TOML_SECTION, path))

    def scan_parent_until(self, starting_point, ending_point):
        """
        Scan directories for a user config file from starting point up to ending point.

        Arguments:
            starting_point (Path): The directory path from where to start searching.
            ending_point (Path): The directory path from where to end searching. This
                path must be a parent (direct or not) of the starting point, else the
                process will go up until root.

        Returns:
            Path: Path of found config file or None if no config file has been found.
        """
        for v in starting_point.parents:
            # Stop scanning at ending point parent path
            if v == ending_point.parent:
                break

            logger.debug("Looking for: {}".format(v / CONFIG_USER_FILENAME))
            if (v / CONFIG_USER_FILENAME).exists():
                return v / CONFIG_USER_FILENAME

        return None

    def find(self, starting_point, ending_point=None):
        """
        Try to find an elligible configuration file to load.

        * Firstly it will try to find a project config in *starting point* directory;
        * Then try to find a user config, going back up until the *endpoint point*
          directory;

        Once a valid config file is found, the finding process stops.

        A project config without the required Comb section is just ignored and
        won't stop to search for an user config.

        Finally a config file must be a valid TOML file with a section for
        Comb, if any found config is not valid TOML, an error will be raised.

        Arguments:
            starting_point (Path): The directory path where to start searching.

        Keyword Arguments:
            ending_point (Path): The top level directory where to stop going back up
                for searching an user config file. The starting point path must be
                in the endpoint point, else the latter is ignored and user config is
                only searched in the starting point.

        Returns:
            Path: A path to a valid config file if found else None.
        """
        project_config = starting_point / CONFIG_PROJECT_FILENAME

        # Direct path holding project config
        # In case of failure, this won't block searching for user config
        if project_config.exists():
            try:
                parsed = self.parse(project_config)
            except ConfigLoaderInvalid:
                msg = "Found a project configuration but not elligible: {}"
                logger.debug(msg.format(project_config))
            else:
                if parsed:
                    return parsed

        # Direct path holding user config
        if (starting_point / CONFIG_USER_FILENAME).exists():
            msg = "Found configuration path: {}"
            logger.debug(msg.format(starting_point / CONFIG_USER_FILENAME))
            return self.parse(starting_point / CONFIG_USER_FILENAME)

        # Ensure we have an ending_point, default to the user directory
        if ending_point is None:
            ending_point = Path.home()

            # Ensure the starting point comes from ending point else we stop there
            if not starting_point.is_relative_to(ending_point):
                msg = "Starting path is not relative to ending path: {}"
                logger.debug(msg.format(ending_point))
                return None

        # Looking for possible user config from current dir up to parent home dir
        user_config = self.scan_parent_until(starting_point, ending_point)
        if user_config:
            return self.parse(user_config)

        # Not any elligible config has been found
        return None

    def discover(self, conf=None, no_discovery=False):
        """
        Discover the current configuration.
        """
        if conf:
            logger.debug("Loading given configuration path: {}".format(conf))
            return self.parse(conf)

        # No explicit conf path has been given, try to find one if it is allowed
        if not no_discovery:
            logger.debug("Trying to find a configuration")
            config = self.find(Path.cwd())

            if config:
                return config

        # As default we return the config with initial values
        logger.debug("Ended using configuration from options only")
        return self.get_object()
