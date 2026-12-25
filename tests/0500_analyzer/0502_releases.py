import datetime
import logging

import pytest

from packaging.version import Version

from dependency_comb import __pkgname__
from dependency_comb.analyzer import RequirementsAnalyzer


@pytest.mark.parametrize("name, filename, expected", [
    ("foo", "foo-0.3.3.tar.gz", "0.3.3"),
    ("foo-bar", "foo-bar-0.1.2.tar.gz", "0.1.2"),
    ("foo-bar", "foo_bar-0.1.2.tar.gz", "0.1.2"),
    ("foo-bar", "foo_bar-1.tar.gz", "1"),
    ("foo-bar", "foo-bar-1.0-alpha-42.tar.gz", "1.0-alpha-42"),
    ("foo-bar", "foo_bar-0.1.2-py3-none-any.whl", "0.1.2"),
    ("foo-bar", "foo-bar-0.1.2.win32.exe", "0.1.2"),
])
def test_get_distribution_version_valid(name, filename, expected):
    """
    Method should extract the correct version number from given distribution filename.
    """
    analyzer = RequirementsAnalyzer()
    version, dist_type = analyzer.get_distribution_version(name, filename)
    assert version == Version(expected)


@pytest.mark.parametrize("name, filename, expected", [
    ("foo-bar", "foo-bar-0.1.2-py2.4-win32.egg", "0.1.2"),
])
def test_get_distribution_version_invalid(name, filename, expected, caplog):
    """
    When distribution filename is invalid the method should not raise an exception and
    rather output a message to logger
    """
    caplog.set_level(logging.DEBUG, logger=__pkgname__)

    analyzer = RequirementsAnalyzer()
    version, dist_type = analyzer.get_distribution_version(name, filename)
    assert version is None
    assert dist_type == "invalid"
    assert caplog.record_tuples == [
        (
            __pkgname__,
            10,
            (
                "Release distribution filename can not be parsed correctly and will "
                "be ignored: {}".format(filename)
            )
        ),
    ]


def test_format_releases_payload(settings):
    """
    Method should collect all eligible releases.
    """
    allowed_formats = (
        "sdist",
        "wheel",
    )

    env = {"python_version": "3.0"}

    payload = {
        "files": [
            # Does not fit to python requirement for given environment
            {
                "filename": "foo-bar-0.0.1.zip",
                "requires-python": "<3.0.0",
                "upload-time": "2015-03-07T01:22:06.950722Z",
                "yanked": False,
            },
            # Three 0.1.0 valid releases, only keep the oldest one
            {
                "filename": "foo-bar-0.1.0.zip",
                "requires-python": None,
                "upload-time": "2016-03-07T01:22:06.950722Z",
                "yanked": False,
            },
            {
                "filename": "foo-bar-0.1.0.tar.gz",
                "requires-python": None,
                "upload-time": "2016-04-07T01:22:06.950722Z",
                "yanked": False,
            },
            {
                "filename": "foo_bar-0.1.0-py3-none-any.whl",
                "requires-python": None,
                "upload-time": "2016-05-07T01:22:06.950722Z",
                "yanked": False,
            },
            # Yanked
            {
                "filename": "foo-bar-0.1.1.tar.gz",
                "requires-python": None,
                "upload-time": "2016-04-07T01:22:06.950722Z",
                "yanked": True,
            },
            # Valid and even match explicitely python requirement
            {
                "filename": "foo-bar-0.2.0.tar.gz",
                "requires-python": ">=3.0",
                "upload-time": "2017-03-07T01:22:06",
                "yanked": False,
            },
        ]
    }

    analyzer = RequirementsAnalyzer(allowed_distribution_formats=allowed_formats)
    results = list(
        analyzer.format_releases_payload("foo-bar", payload, environment=env)
    )
    assert results == [
        {
            "number": "0.1.0",
            "version": Version("0.1.0"),
            "dist_type": "sdist",
            "requires_python": None,
            "published_at": datetime.datetime(2016, 3, 7, 1, 22, 6),
        },
        {
            "number": "0.2.0",
            "version": Version("0.2.0"),
            "dist_type": "sdist",
            "requires_python": ">=3.0",
            "published_at": datetime.datetime(2017, 3, 7, 1, 22, 6),
        },
    ]
