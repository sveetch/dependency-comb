from pathlib import Path

import pytest

from dependency_comb.defaults import (
    API_TIMEOUT,
    API_CHUNK,
    API_PAUSE,
    CACHE_RELATIVE_FILEPATH,
)
from dependency_comb.exceptions import ConfigLoaderError
from dependency_comb.models import ProjectConfiguration


def test_empty():
    """
    Empty config should have the default values.
    """
    config = ProjectConfiguration()

    # Check some expected default values
    assert config.api_timeout == API_TIMEOUT
    assert config.api_chunk == API_CHUNK
    assert config.api_pause == API_PAUSE
    assert config.environment == {}
    assert config.origin is None


def test_environment_invalid():
    """
    With an invalid path, either from a string or a Path object, an error should be
    raised.
    """
    with pytest.raises(ConfigLoaderError) as excinfo:
        ProjectConfiguration(environment="nope")

    assert str(excinfo.value) == ("Value for option 'environment' is not a valid path.")

    with pytest.raises(ConfigLoaderError) as excinfo:
        ProjectConfiguration(environment=Path("nope"))

    assert str(excinfo.value) == ("Value for option 'environment' is not a valid path.")


def test_environment_valid(tmp_path):
    """
    The 'environment' value should be well set with a dict, a string for a path to a
    JSON file or a Path object to a JSON file.
    """
    config = ProjectConfiguration(environment={"foo": "bar"})

    # Check some expected default values
    assert config.environment == {"foo": "bar"}

    env_path = tmp_path / "env.json"
    env_path.write_text("{\"foo\": \"bar\"}")

    config = ProjectConfiguration(environment=env_path)
    assert config.api_pause == API_PAUSE
    assert config.environment == {"foo": "bar"}

    config = ProjectConfiguration(environment=str(env_path))
    assert config.api_pause == API_PAUSE
    assert config.environment == {"foo": "bar"}


def test_cache_path_valid(tmp_path):
    """
    The 'cache_path' value should be resolved to an absolute path from either a
    path in a string or a Path object.
    """
    config = ProjectConfiguration()
    assert config.cache_path == Path(CACHE_RELATIVE_FILEPATH).expanduser()

    config = ProjectConfiguration(cache_path=None)
    assert config.cache_path is None

    config = ProjectConfiguration(cache_path="foo/bar.sqlite")
    assert config.cache_path == Path.cwd() / "foo/bar.sqlite"

    config = ProjectConfiguration(cache_path=Path("foo/bar.sqlite"))
    assert config.cache_path == Path.cwd() / "foo/bar.sqlite"

    config = ProjectConfiguration(cache_path=Path("/foo/bar.sqlite"))
    assert config.cache_path == Path("/foo/bar.sqlite")

    config = ProjectConfiguration(cache_path="/foo/bar.sqlite")
    assert config.cache_path == Path("/foo/bar.sqlite")


def test_load(tmp_path):
    """
    Load method should correctly load all given and allowed options, resolving
    environment or cache path.
    """
    env_path = tmp_path / "env.json"
    env_path.write_text("{\"foo\": \"bar\"}")

    config = ProjectConfiguration(environment={"ping": "pong"})

    # Load a config
    config.load({
        "nope": "non",
        "origin": "no",
        "api_pause": 33,
        "environment": env_path,
    })
    #  Unallowed option 'nope' is ignored
    assert hasattr(config, "nope") is False
    assert config.api_pause == 33
    # Path to JSON file for environment is parsed and loaded
    assert config.environment == {"foo": "bar"}
    # Cache path default left unchanged
    assert config.cache_path == Path(CACHE_RELATIVE_FILEPATH).expanduser()
    # Origin is not allow to be loaded
    assert config.origin is None

    # Load a new config
    config = ProjectConfiguration()
    config.load(
        {
            "cache_path": "~/plop.sqlite",
            "disabled_failures": True,
        },
        origin=tmp_path / "plop.toml",
    )
    # Given cache_path is well resolved
    assert config.cache_path == Path.home() / "plop.sqlite"
    # Origin is well set
    assert config.origin == tmp_path / "plop.toml"
    # Boolean is well set
    assert config.disabled_failures is True
