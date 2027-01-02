import logging
from pathlib import Path

import pytest

from dependency_comb.defaults import (
    API_TIMEOUT,
    CONFIG_PROJECT_FILENAME,
    CONFIG_TOML_SECTION,
    CONFIG_USER_FILENAME,
)
from dependency_comb.loaders.configuration import ConfigLoader
from dependency_comb.exceptions import ConfigLoaderError, ConfigLoaderInvalid
from dependency_comb import __pkgname__

from tests.utils import build_toml_config


def test_project_missing_invalid(tmp_path):
    """
    Given config source must be a valid TOML file.
    """
    loader = ConfigLoader()

    config_path = tmp_path / CONFIG_PROJECT_FILENAME
    config_path.write_text("niet")

    with pytest.raises(ConfigLoaderError) as excinfo:
        loader.find(tmp_path)

    assert str(excinfo.value) == (
        "Invalid TOML format: Expected '=' after a key in a key/value pair (at end "
        "of document)"
    )


def test_user_missing_invalid(tmp_path):
    """
    Given config source must be a valid TOML file.
    """
    loader = ConfigLoader()

    config_path = tmp_path / CONFIG_USER_FILENAME
    config_path.write_text("niet")

    with pytest.raises(ConfigLoaderError) as excinfo:
        loader.find(tmp_path)

    assert str(excinfo.value) == (
        "Invalid TOML format: Expected '=' after a key in a key/value pair (at end "
        "of document)"
    )


def test_project_missing_section(tmp_path, caplog):
    """
    No exception should be raised if TOML source for an user config misses the
    required section, rather the method will return None and log a debug message.
    """
    caplog.set_level(logging.DEBUG)

    loader = ConfigLoader()

    config_path = tmp_path / CONFIG_PROJECT_FILENAME
    config_path.write_text(build_toml_config({"formatter": "json"}, prolog=False))

    assert loader.find(tmp_path) is None
    assert caplog.record_tuples == [
        (
            __pkgname__,
            logging.DEBUG,
            "Trying to parse TOML config: {}".format(config_path),
        ),
        (
            __pkgname__,
            logging.DEBUG,
            "Found a project configuration but not elligible: {}".format(config_path),
        ),
        (
            __pkgname__,
            logging.DEBUG,
            "Starting path is not relative to ending path: {}".format(Path.home()),
        ),
    ]


def test_user_missing_section(tmp_path):
    """
    An exception should be raised if TOML source for a project config misses the
    required section.
    """
    loader = ConfigLoader()

    config_path = tmp_path / CONFIG_USER_FILENAME
    config_path.write_text(build_toml_config({"formatter": "json"}, prolog=False))

    with pytest.raises(ConfigLoaderInvalid) as excinfo:
        loader.find(tmp_path)

    assert str(excinfo.value) == (
        "Found configuration does not include the required section "
        "'{}': {}".format(CONFIG_TOML_SECTION, config_path)
    )


def test_project_config(tmp_path):
    """
    Given config should be loaded to override default option values.
    """
    loader = ConfigLoader()

    config_path = tmp_path / CONFIG_PROJECT_FILENAME
    config_path.write_text(
        build_toml_config({
            "api_chunk": 42,
            "formatter": "json",
            "origin": "bar",
        })
    )

    found = loader.find(tmp_path)

    # Default values are not changed
    assert found.api_timeout == API_TIMEOUT
    # Origin is automatically filled from loader and can not be overriden loaded options
    assert found.origin == config_path
    # Overrided options from loaded values
    assert found.api_chunk == 42
    assert found.formatter == "json"


def test_user_config(tmp_path, caplog):
    """
    Directories are scanned for an user config file from starting point to the ending
    point.
    """
    caplog.set_level(logging.DEBUG)

    loader = ConfigLoader()

    base = tmp_path / "base"
    middle = base / "middle"
    leaf = middle / "leaf"
    leaf.mkdir(parents=True)

    config_path = middle / CONFIG_USER_FILENAME
    config_path.write_text(
        build_toml_config({
            "api_chunk": 42,
            "formatter": "json",
            "origin": "bar",
        })
    )

    # No config can be found from root tmp path
    assert loader.find(tmp_path) is None

    # Config can be found directly in starting point
    found = loader.find(middle)
    assert found.api_timeout == API_TIMEOUT
    assert found.origin == config_path
    assert found.api_chunk == 42
    assert found.formatter == "json"

    # With the proper ending_point we can dig up to a parent directory with a config
    found = loader.find(leaf, ending_point=base)
    assert found.api_timeout == API_TIMEOUT
    assert found.origin == config_path
    assert found.api_chunk == 42
    assert found.formatter == "json"

    # Add new project config in leaf directory
    project_at_leaf = leaf / CONFIG_PROJECT_FILENAME
    project_at_leaf.write_text("foo = 99")

    # Add new user config in leaf directory
    user_at_leaf = leaf / CONFIG_USER_FILENAME
    user_at_leaf.write_text(
        build_toml_config({"api_chunk": 12})
    )

    # The top level file wins (here at root of starting point), also the invalid
    # project config is ignored and do not block user config search
    found = loader.find(leaf, ending_point=base)
    assert found.api_timeout == API_TIMEOUT
    assert found.origin == user_at_leaf
    assert found.api_chunk == 12
