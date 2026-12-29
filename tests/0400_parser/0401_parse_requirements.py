import json
from pathlib import Path

import pytest
from freezegun import freeze_time

from packaging.requirements import Marker, Requirement, SpecifierSet

from dependency_comb.exceptions import RequirementsParserError
from dependency_comb.parser import RequirementsParser
from dependency_comb.utils.jsons import ExtendedJsonEncoder


@freeze_time("2024-07-25 10:00:00")
def test_from_file(settings):
    """
    Parser should be able to parse requirements with valid Pip syntax from a file then
    return requirements objects.
    """
    sample_source = settings.requirements_path / "complete.txt"
    expected = settings.fixtures_path / "parsed/complete.json"
    parser = RequirementsParser()

    basepath, results = parser.parse_requirements(
        sample_source,
        basepath=settings.requirements_path
    )

    # Turn data to JSON to stringify some objects and then load it as Python object to
    # make assert
    serialized = json.loads(
        json.dumps(results, indent=4, cls=ExtendedJsonEncoder)
    )
    assert serialized == json.loads(expected.read_text())


@freeze_time("2024-07-25 10:00:00")
def test_from_file_without_basepath(settings):
    """
    Parser should be able to parse requirements with valid Pip syntax from a file
    without basepath then return requirements objects.
    """
    sample_source = settings.requirements_path / "complete.txt"
    expected = settings.fixtures_path / "parsed/complete.json"
    parser = RequirementsParser()

    basepath, results = parser.parse_requirements(sample_source)

    # Turn data to JSON to stringify some objects and then load it as Python object to
    # make assert
    serialized = json.loads(
        json.dumps(results, indent=4, cls=ExtendedJsonEncoder)
    )
    assert serialized == json.loads(expected.read_text())


@freeze_time("2024-07-25 10:00:00")
def test_from_string(settings):
    """
    Parser should be able to parse requirements with valid Pip syntax from a string
    then return requirements objects.
    """
    sample_source = settings.requirements_path / "complete.txt"
    expected = settings.fixtures_path / "parsed/complete.json"
    parser = RequirementsParser()

    # NOTE: Neutralize 'origin' field from expected data
    expected_no_basepath = []
    for item in json.loads(expected.read_text()):
        item["origin"] = None
        expected_no_basepath.append(item)

    basepath, results = parser.parse_requirements(sample_source.read_text())

    # Turn data to JSON to stringify some objects and then load it as Python object to
    # make assert
    serialized = json.loads(
        json.dumps(results, indent=4, cls=ExtendedJsonEncoder)
    )
    assert serialized == expected_no_basepath


def test_markers(settings):
    """
    When environment is given, it will be used to evaluate requirement markers against
    environment variables to eliminate requirement that does not match.
    """
    sample_source = (
        "django\n"
        "foo ; python_version < \"2.7\"\n"
        "bar ; os_name == \"linux\"\n"
        "nope ; platform_system == \"plop\"\n"
    )
    parser = RequirementsParser()

    basepath, results = parser.parse_requirements(sample_source, environment={
        "python_version": "3.0",
        "os_name": "linux",
    })

    data = {
        pkg.serialize()["name"]: pkg.serialize()
        for pkg in results
    }

    # Only assert on some relevant fields
    assert data["django"]["name"] == "django"
    assert data["django"]["status"] == "parsed"
    assert data["django"]["marker"] is None
    assert data["django"]["parsed"] == Requirement("django")

    assert data["foo"]["name"] == "foo"
    assert data["foo"]["status"] == "marker-reject"
    assert data["foo"]["marker"] == Marker("python_version < \"2.7\"")
    assert data["foo"]["parsed"] == Requirement("foo; python_version < \"2.7\"")

    assert data["bar"]["name"] == "bar"
    assert data["bar"]["status"] == "parsed"
    assert data["bar"]["marker"] == Marker("os_name == \"linux\"")
    assert data["bar"]["parsed"] == Requirement("bar; os_name == \"linux\"")

    assert data["nope"]["name"] == "nope"
    assert data["nope"]["status"] == "marker-reject"
    assert data["nope"]["marker"] == Marker("platform_system == \"plop\"")
    assert data["nope"]["parsed"] == Requirement("nope; platform_system == \"plop\"")


def test_includes(settings):
    """
    Parser should replace inclusion directive with their resolved requirement
    content if basepath is given.

    TODO: Another one for inclusion absolute path
    """
    sample_source = settings.fixtures_path / "nested_requirements/base.txt"
    parser = RequirementsParser()

    basepath, results = parser.parse_requirements(
        sample_source.read_text(),
        basepath=settings.fixtures_path / "nested_requirements",
    )

    data = {
        pkg.serialize()["name"]: pkg.serialize()
        for pkg in results
    }

    assert data["django"]["name"] == "django"
    assert data["django"]["status"] == "parsed"
    assert data["django"]["parsed"] == Requirement("django<1.12,>=1.11")
    assert data["django"]["source"] == "django>=1.11,<1.12"
    assert data["django"]["specifier"] == SpecifierSet("<1.12,>=1.11")

    assert data["diskette"]["name"] == "diskette"
    assert data["diskette"]["status"] == "parsed"
    assert data["diskette"]["parsed"] == Requirement("diskette")
    assert data["diskette"]["source"] == "diskette"
    assert data["diskette"]["specifier"] == SpecifierSet("")

    assert data["boussole"]["name"] == "boussole"
    assert data["boussole"]["status"] == "parsed"
    assert data["boussole"]["parsed"] == Requirement("boussole<=2.1.2")
    assert data["boussole"]["source"] == "boussole<=2.1.2"
    assert data["boussole"]["specifier"] == SpecifierSet("<=2.1.2")

    assert data["django-admin-shortcuts"]["name"] == "django-admin-shortcuts"
    assert data["django-admin-shortcuts"]["status"] == "parsed"
    assert data["django-admin-shortcuts"]["parsed"] == Requirement(
        "django-admin-shortcuts==1.2.6"
    )
    assert data["django-admin-shortcuts"]["source"] == "django-admin-shortcuts==1.2.6"
    assert data["django-admin-shortcuts"]["specifier"] == SpecifierSet("==1.2.6")


def test_include_notfound(settings):
    """
    A RequirementsParserError exception should be raised with a proper message when
    included source file is not found.
    """
    sample_source = settings.fixtures_path / "nested_requirements/base.txt"
    included_source = settings.fixtures_path / "dev.txt"
    parser = RequirementsParser()

    with pytest.raises(RequirementsParserError) as excinfo:
        parser.parse_requirements(
            sample_source.read_text(),
            basepath=settings.fixtures_path,
        )

    assert str(excinfo.value) == (
        "Unable to find included source: {}".format(included_source)
    )


def test_include_absolute_path(settings, tmp_path):
    """
    Absolute path for inclusion is well supported.

    However they don't display well because they are still relativized to basepath.
    """
    parser = RequirementsParser()

    # Build sample directory structure
    foo_path = tmp_path / "foo"
    foo_path.mkdir()

    ping_path = tmp_path / "ping"
    ping_path.mkdir()

    # Create requirement in directory 'foo'
    base_path = foo_path / "base.txt"
    base_path.write_text(
        "django>=1.11"
        "\n-r {}/middle.txt".format(ping_path)
    )

    # In directory aside 'foo'
    middle_path = ping_path / "middle.txt"
    middle_path.write_text(
        "diskette"
        "\n-r {}/minimal.txt".format(settings.requirements_path)
    )

    # Start to parse base requirements
    basepath, results = parser.parse_requirements(
        base_path,
        path=base_path,
        basepath=base_path.parent
    )

    fields = ("name", "source", "status", "origin")
    assert [v.serialize(allows_only=fields) for v in results] == [
        {
            "source": "django>=1.11",
            "origin": Path("base.txt"),
            "name": "django",
            "status": "parsed",
        },
        {
            "source": "diskette",
            "origin": Path("../ping/middle.txt"),
            "name": "diskette",
            "status": "parsed",
        },
        {
            "source": "django>=1.11,<1.12",
            "origin": Path(
                "../../../../..{}/minimal.txt".format(settings.requirements_path)
            ),
            "name": "django",
            "status": "duplicated",
        },
        {
            "source": "./downloads/numpy-1.9.2-cp34-none-win32.whl",
            "origin": Path(
                "../../../../..{}/minimal.txt".format(settings.requirements_path)
            ),
            "name": None,
            "status": "unsupported-localpath",
        },
        {
            "source": "django>=1.11",
            "origin": Path(
                "../../../../..{}/minimal.txt".format(settings.requirements_path)
            ),
            "name": "django",
            "status": "duplicated",
        },
    ]


def test_include_path_outside_basepath(settings, tmp_path):
    """
    Inclusion path resolution should work even when path is outside basepath, in
    this case the path should be resolved with some '../'.
    """
    parser = RequirementsParser()

    # Build sample directory structure
    foo_path = tmp_path / "foo"
    foo_path.mkdir()
    bar_path = foo_path / "bar"
    bar_path.mkdir()

    ping_path = tmp_path / "ping"
    ping_path.mkdir()
    pong_path = ping_path / "pong"
    pong_path.mkdir()

    # Create requirement files
    base_path = bar_path / "base.txt"
    base_path.write_text("django>=1.11\n-r ../../middle.txt")

    middle_path = tmp_path / "middle.txt"
    middle_path.write_text(
        "requests\n./downloads/numpy-1.9.2-cp34-none-win32.whl"
        "\n-r ping/pong/leaf.txt"
    )

    leaf_path = pong_path / "leaf.txt"
    leaf_path.write_text("urllib3\ndjango")

    # Start to parse base requirements
    basepath, results = parser.parse_requirements(
        base_path,
        path=base_path,
        basepath=base_path.parent
    )

    # We only care for a few set of PackageRequirement fields
    fields = ("name", "source", "status", "origin")
    assert [v.serialize(allows_only=fields) for v in results] == [
        {
            "source": "django>=1.11",
            "origin": Path("base.txt"),
            "name": "django",
            "status": "parsed",
        },
        {
            "source": "requests",
            "origin": Path("../../middle.txt"),
            "name": "requests",
            "status": "parsed",
        },
        {
            "source": "./downloads/numpy-1.9.2-cp34-none-win32.whl",
            "origin": Path("../../middle.txt"),
            "name": None,
            "status": "unsupported-localpath",
        },
        {
            "source": "urllib3",
            "origin": Path("../../ping/pong/leaf.txt"),
            "name": "urllib3",
            "status": "parsed",
        },
        {
            "source": "django",
            "origin": Path("../../ping/pong/leaf.txt"),
            "name": "django",
            "status": "duplicated",
        },
    ]


def test_circular(settings):
    """
    Parser should detect a circular reference in included requirement files and raise
    an error.
    """
    sample_source = settings.fixtures_path / "nested_requirements/circular_parent.txt"
    parser = RequirementsParser()

    with pytest.raises(RequirementsParserError) as excinfo:
        parser.parse_requirements(
            sample_source,
            basepath=settings.fixtures_path / "nested_requirements",
        )

    assert str(excinfo.value) == (
        "File 'circular_leaf.txt' try to include the parent file 'circular_parent.txt' "
        "that would lead to a circular reference."
    )


def test_circular_outside_basepath(tmp_path):
    """
    A cycle outside the starting directory should name both included files.
    """
    project = tmp_path / "project"
    project.mkdir()
    source = project / "requirements.txt"
    source.write_text("-r ../base.txt")
    (tmp_path / "base.txt").write_text("-r shared.txt")
    (tmp_path / "shared.txt").write_text("-r base.txt")

    with pytest.raises(RequirementsParserError) as excinfo:
        RequirementsParser().parse_requirements(source)

    assert str(excinfo.value) == (
        "File '{}' try to include the parent file '{}' "
        "that would lead to a circular reference."
    ).format(Path("../shared.txt"), Path("../base.txt"))


@pytest.mark.parametrize("lines, expected", [
    (
        [
            "Django",
            "emencia-django-staticpages",
            "Django",
        ],
        [
            ("Django", "", "parsed"),
            ("emencia-django-staticpages", "", "parsed"),
            ("Django", "", "duplicated"),
        ],
    ),
    (
        [
            "Django",
            "emencia-django-staticpages",
            "Django==5.2",
        ],
        [
            ("Django", "==5.2", "parsed"),
            ("emencia-django-staticpages", "", "parsed"),
            ("Django", "==5.2", "duplicated"),
        ],
    ),
    (
        [
            "Django",
            "emencia-django-staticpages",
            "Django>=5.2",
            "Django==6.0",
        ],
        [
            ("Django", "==6.0,>=5.2", "parsed"),
            ("emencia-django-staticpages", "", "parsed"),
            ("Django", ">=5.2", "duplicated"),
            ("Django", "==6.0", "duplicated"),
        ],
    ),
    (
        [
            "Django",
            "Django>=3.2",
            "Django>=4.2",
            "Django>=5.2",
            "Django<6.1",
        ],
        [
            ("Django", "<6.1,>=3.2,>=4.2,>=5.2", "parsed"),
            ("Django", ">=3.2", "duplicated"),
            ("Django", ">=4.2", "duplicated"),
            ("Django", ">=5.2", "duplicated"),
            ("Django", "<6.1", "duplicated"),
        ],
    ),
])
def test_parse_duplicates(settings, lines, expected):
    """
    Method should detect duplicate, mark them in status and initial requirement
    occurence may be updated from duplicates specifiers.
    """
    parser = RequirementsParser()
    basepath, requirements = parser.parse_requirements("\n".join(lines))
    results = [(v.name, str(v.specifier), v.status) for v in requirements]
    assert results == expected


def test_parse_duplicates_error(settings):
    """
    Parser should raise an error in cases of duplicate requirements with a
    specifier conflict.
    """
    parser = RequirementsParser()

    lines = [
        "Django<5",
        "emencia-django-staticpages",
        "Django>5.2",
    ]
    with pytest.raises(RequirementsParserError) as excinfo:
        parser.parse_requirements("\n".join(lines))

    assert str(excinfo.value) == (
        "A duplicate requirement for 'Django' at line 3 requires a version '>5.2' in "
        "conflict with initial requirement version '<5'."
    )
