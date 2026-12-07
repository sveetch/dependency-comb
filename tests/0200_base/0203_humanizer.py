import datetime

from freezegun import freeze_time

from dependency_comb.utils.humanizer import pluralize, timesince


def test_pluralize():
    """
    Return callable should return either the singular or plural form depending given
    number value.
    """
    # Basic
    assert pluralize("{num} year", "{num} years")(0) == "0 year"
    assert pluralize("{num} year", "{num} years")(1) == "1 year"
    assert pluralize("{num} year", "{num} years")(5) == "5 years"


@freeze_time("2024-07-25 10:00:00")
def test_timesince():
    """
    Should return correct 'time since'
    """
    resolved_release = datetime.datetime(2018, 1, 2, 1, 2, 8)
    highest_release = datetime.datetime(2024, 10, 8, 14, 53, 5)

    assert timesince(resolved_release) == "6 years, 6 months"
    assert timesince(resolved_release, allow_wrapping=False) == "6 years, 6 months"

    # When given date is higher than now, we need to use reversed
    assert timesince(highest_release, reversed=True) == "2 months, 1 week"

    # Return an empty delta when given date is higher than 'now' arg value (default
    # 'now' here)
    assert timesince(highest_release) == "0 minute"
