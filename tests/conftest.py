"""
Pytest fixtures
"""
from pathlib import Path

import pytest

import dependency_comb
from dependency_comb.compat.click_support import RICH_CLICK_ENABLED
from dependency_comb.compat.rich_support import RICH_ENABLED

from tests.utils import skip_api_condition


class FixturesSettingsTestMixin(object):
    """
    A mixin containing settings about application. This is almost only about useful
    paths which may be used in tests.

    Attributes:
        application_path (pathlib.Path): Absolute path to the application directory.
        package_path (pathlib.Path): Absolute path to the package directory.
        tests_dir (pathlib.Path): Directory name which include tests.
        tests_path (pathlib.Path): Absolute path to the tests directory.
        fixtures_dir (pathlib.Path): Directory name which include tests datas.
        fixtures_path (pathlib.Path): Absolute path to the tests datas.
        apicache_dir (pathlib.Path): Directory name which include API cache datas.
        apicache_path (pathlib.Path): Absolute path to the API cache directory.
        configurations_dir (pathlib.Path): Directory name which include configuration
            samples.
        configurations_path (pathlib.Path): Absolute path to the configuration
            samples directory.
        requirements_dir (pathlib.Path): Directory name which include requirements
            samples.
        requirements_path (pathlib.Path): Absolute path to the requirements samples.
    """
    def __init__(self):
        self.application_path = Path(
            dependency_comb.__file__
        ).parents[0].resolve()

        self.package_path = self.application_path.parent

        self.tests_dir = "tests"
        self.tests_path = self.package_path / self.tests_dir

        self.fixtures_dir = "data_fixtures"
        self.fixtures_path = self.tests_path / self.fixtures_dir

        self.apicache_dir = "api_save"
        self.apicache_path = self.fixtures_path / self.apicache_dir

        self.configurations_dir = "configurations"
        self.configurations_path = self.fixtures_path / self.configurations_dir

        self.requirements_dir = "requirements"
        self.requirements_path = self.fixtures_path / self.requirements_dir

    def format(self, content):
        """
        Format given string to include some values related to this application.

        Arguments:
            content (str): Content string to format with possible values.

        Returns:
            str: Given string formatted with possible values.
        """
        return content.format(
            HOMEDIR=Path.home(),
            PACKAGE=str(self.package_path),
            APPLICATION=str(self.application_path),
            TESTS=str(self.tests_path),
            FIXTURES=str(self.fixtures_path),
            VERSION=dependency_comb.__version__,
        )

    @property
    def is_api_request_enabled(self):
        """
        Return condition value for API request activation.

        Returns:
            boolean: True if API request is enabled else False.
        """
        return skip_api_condition


def pytest_report_header(config):
    """
    Report some project useful information while running tests.

    This is automatically discovered from Pytest because of 'config' fixture usage.
    """
    return [
        "Enabled API: {}".format(
            not skip_api_condition
        ),
        "Enabled Rich: {}".format(RICH_ENABLED),
        "Enabled Rich-click: {}".format(RICH_CLICK_ENABLED),
    ]


@pytest.fixture(scope="function")
def temp_builds_dir(tmp_path):
    """
    Prepare a temporary build directory.

    NOTE: You should use directly the "tmp_path" fixture in your tests.
    """
    return tmp_path


@pytest.fixture(scope="module")
def settings():
    """
    Initialize and return settings for tests.

    Example:
        You may use it like: ::

            def test_foo(settings):
                print(settings.package_path)
                print(settings.format("Application version: {VERSION}"))
    """
    return FixturesSettingsTestMixin()
