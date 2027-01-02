import logging

import pytest

from dependency_comb.analyzer import RequirementsAnalyzer

from tests.utils import skip_api_condition


# Skip marker decorator for tests depending on a API key usage
api_allowed = pytest.mark.skipif(skip_api_condition, reason="API request is disabled")


@api_allowed
def test_enabled(caplog, settings, tmp_path):
    """
    Ensure cache is working when enabled.
    """
    caplog.set_level(logging.DEBUG)

    cache_path = tmp_path / "foo.sqlite"
    analyzer = RequirementsAnalyzer(cache_path=cache_path)

    payload = analyzer.endpoint_package_detail("diskette").json()

    assert payload["info"]["name"] == "diskette"
    assert cache_path.exists() is True
    # We should have some logs from requests-cache or urllib3
    assert len([
        v[0] for v in caplog.record_tuples if v[0].startswith("requests_cache")
    ]) > 0
    assert len([v[0] for v in caplog.record_tuples if v[0].startswith("urllib3")]) > 0


@api_allowed
def test_disabled(caplog, settings, tmp_path):
    """
    Ensure cache is correctly disabled.
    """
    caplog.set_level(logging.DEBUG)

    analyzer = RequirementsAnalyzer()

    payload = analyzer.endpoint_package_detail("diskette").json()

    assert payload["info"]["name"] == "diskette"
    # We should not see any logs from requests-cache or urllib3
    assert len([
        v[0] for v in caplog.record_tuples if v[0].startswith("requests_cache")
    ]) == 0
    assert len([v[0] for v in caplog.record_tuples if v[0].startswith("urllib3")]) == 2
