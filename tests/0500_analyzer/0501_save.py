import logging

from dependency_comb import __pkgname__
from dependency_comb.analyzer import RequirementsAnalyzer


def test_save_available(caplog, settings):
    """
    Ensure save is used when related file exists.
    """
    caplog.set_level(logging.DEBUG, logger=__pkgname__)

    savedir = settings.fixtures_path / "api_save"
    analyzer = RequirementsAnalyzer(savedir=savedir)

    # Dummy request function that is expected to be ignored when save is available
    def fake(name):
        return "Nope"

    payload = analyzer.get_save_or_request(
        "diskette",
        "diskette.detail.json",
        fake,
        "payload"
    )

    # We can safely assert on version since it have been frozen in saved detail request
    assert payload["info"]["name"] == "diskette"
    assert payload["info"]["version"] == "0.3.6"

    assert caplog.record_tuples == [
        (__pkgname__, 10, "Get package payload for 'diskette'"),
        (__pkgname__, 10, "Loading data from save"),
    ]


def test_save_missing(caplog, settings, tmp_path):
    """
    Ensure request method is executed when there is no related save file.
    """
    caplog.set_level(logging.DEBUG, logger=__pkgname__)

    analyzer = RequirementsAnalyzer(savedir=tmp_path)

    # Fake response object to simulate requests.Response and avoid a real request
    class FakeResponse:
        url = "http://dummy"
        status_code = 200

        def json(self, *args, **kwargs):
            return "Ping API"

    # Dummy function that should be called and return a Dummy response
    def fake(name):
        return FakeResponse()

    payload = analyzer.get_save_or_request(
        "dummycomb",
        "dummycomb.detail.json",
        fake,
        "payload"
    )

    assert payload == "Ping API"

    assert caplog.record_tuples == [
        (__pkgname__, 10, "Get package payload for 'dummycomb'"),
        (__pkgname__, 10, "[200] API response from http://dummy"),
        (__pkgname__, 10, "Writing save: {}/dummycomb.detail.json".format(tmp_path)),
    ]


def test_get_package_data_from_save(caplog, settings):
    """
    When save file exists with the given package name it should be used without
    performing any request.
    """
    caplog.set_level(logging.DEBUG, logger=__pkgname__)

    savedir = settings.fixtures_path / "api_save"
    analyzer = RequirementsAnalyzer(savedir=savedir)

    payload = analyzer.get_package_data("source", "diskette")

    assert payload["info"]["name"] == "diskette"
    # We can safely assert on version since it should have been frozen in save and
    # should not change
    assert payload["info"]["version"] == "0.3.6"

    assert caplog.record_tuples == [
        (__pkgname__, 20, "Processing package: diskette"),
        (__pkgname__, 10, "Get package detail for 'diskette'"),
        (__pkgname__, 10, "Loading data from save"),
        (__pkgname__, 10, "Get package releases for 'diskette'"),
        (__pkgname__, 10, "Loading data from save"),
    ]
