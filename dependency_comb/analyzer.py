import json
import logging
import time
from operator import itemgetter

import requests
from packaging.version import Version, InvalidVersion
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from pypi_simple import parse_filename, UnparsableFilenameError
from requests_cache import CachedSession, SQLiteCache

from .exceptions import AnalyzerError, AnalyzerAPIError
from .parser import RequirementsParser
from .utils.lists import split_to_chunks
from .utils.dates import parse_pypi_date
from . import __pkgname__, __version__


logger = logging.getLogger(__pkgname__)


class RequirementsAnalyzer(RequirementsParser):
    """
    Analyzer to get and compute package informations from Pypi for requirements.

    Each package will need to make two requests to get needed informations because
    API don't include all useful informations from the detail endpoint and so we need
    also to collect infos from Legacy API to get more complete releases data.

    Legacy API (also known as the "Simple API") return either a HTML or JSON response,
    depending value of request header "Accept:".

    Keyword Arguments:
        savedir (Path): Directory path where to search and create save files for
            requested packages on API. Given path must already exists.
        api_pause (integer): Pause time in seconds between two request chunks.
        api_timeout (integer): Time in seconds to wait for a request response, if
            response takes more time, it will raise a timeout error.
        api_chunk (integer): How many packages each chunk can process. Concretely the
            full package list to request will be cutted in chunks using this value.
        allowed_distribution_formats (tuple): A list of distribution types allowed for
            releases. Distribution types not in this list will be ignored when
            collecting releases. Default value comes from
            ``RequirementsAnalyzer.DEFAULT_ALLOWED_DISTRIBUTION_FORMATS``.
    Attributes:
        PACKAGE_DETAIL_ENDPOINT (string): Template string to build URL to the Pypi
            JSON API to get package details.
        PACKAGE_RELEASES_ENDPOINT (string): Template string to build URL to the Pypi
            Legacy API to get package releases.
        DEFAULT_ALLOWED_DISTRIBUTION_FORMATS (tuple): Default list of distribution types
            allowed for releases.
        DEFAULT_API_PAUSE (string): Default API pause time in seconds.
        DEFAULT_API_CHUNK (string): Default API chunk length.
        DEFAULT_CACHE_NAME (string): Default name for the cache session when it is
            enabled.
        DEFAULT_CACHE_EXPIRE (string): Default time (in seconds) for cache expiration.
        statistics (dict): A dict of computed statistics values. This is only fulfilled
            from method ``inspect``.
    """
    PACKAGE_DETAIL_ENDPOINT = "https://pypi.org/pypi/{name}/json"
    PACKAGE_RELEASES_ENDPOINT = "https://pypi.org/simple/{name}/"
    DEFAULT_ALLOWED_DISTRIBUTION_FORMATS = (
        "dumb",
        "egg",
        "msi",
        "rpm",
        "sdist",
        "wheel",
        "wininst",
    )
    DEFAULT_API_PAUSE = 1
    DEFAULT_API_CHUNK = 10
    DEFAULT_CACHE_NAME = "pypi_api_cache"
    DEFAULT_CACHE_EXPIRE = 360

    def __init__(self, savedir=None, api_pause=None, api_timeout=None, api_chunk=None,
                 cache_path=None, cache_expire=None, allowed_distribution_formats=None,
                 **kwargs):
        super().__init__(**kwargs)

        self.savedir = savedir
        self.api_chunk = api_chunk or self.DEFAULT_API_CHUNK
        self.api_pause = api_pause or self.DEFAULT_API_PAUSE
        self.api_timeout = api_timeout
        self.allowed_distribution_formats = (
            allowed_distribution_formats or self.DEFAULT_ALLOWED_DISTRIBUTION_FORMATS
        )
        self.statistics = None

        self.request_session = self.get_request_session(path=cache_path)

    def get_request_headers(self):
        """
        Define the custom headers to use in requests to the API.

        Returns:
            dict: Dictionnary of headers to use in a request.
        """
        return {
            "user-agent": "{name}/{version}".format(
                name=__pkgname__,
                version=__version__,
            ),
            # This specific 'accept' header ('application/json' won't work) is only
            # required from Legacy API and JSON API will ignore it, so we let it be a
            # global header
            "Accept": "application/vnd.pypi.simple.v1+json",
        }

    def get_request_session(self, path=None, expire=None):
        """
        Get the request client session to perform requests to the Pypi API.

        Keyword Arguments:
            path (Path): File path where to write the SQLite file to store cache. If
                not given it is assumed to not use cache.
            expire (integer): Time in seconds

        Returns:
            requests.Session or requests_cache.CachedSession: The request client
            session object.
        """
        if not path:
            session = requests.Session()
        else:
            expire = expire or self.DEFAULT_CACHE_EXPIRE
            session = CachedSession(
                cache_name=self.DEFAULT_CACHE_NAME,
                backend=SQLiteCache(path),
                expire_after=expire,
            )

        # Setup global request headers
        session.headers.update(self.get_request_headers())

        return session

    def endpoint_package_detail(self, name):
        """
        Request package detail API endpoint for given package name.

        Arguments:
            name (string): The package name to search for.

        Returns:
            requests.Response: Response object from request.
        """
        endpoint_url = self.PACKAGE_DETAIL_ENDPOINT.format(name=name)
        response = self.request_session.get(
            endpoint_url,
            timeout=self.api_timeout,
        )

        if response.status_code == 404:
            raise AnalyzerAPIError(
                (
                    "API responded a 404 error, package name '{}' is probably "
                    "invalid or not available on Pypi."
                ).format(name),
                http_status=404
            )

        # In case we have an error status that is not taken in charge before
        response.raise_for_status()

        return response

    def endpoint_releases_detail(self, name):
        """
        Request package releases API endpoint for given package name.

        Arguments:
            name (string): The package name to search for.

        Returns:
            requests.Response: Response object from request.
        """
        endpoint_url = self.PACKAGE_RELEASES_ENDPOINT.format(name=name)
        response = self.request_session.get(
            endpoint_url,
            timeout=self.api_timeout,
        )

        if response.status_code == 404:
            raise AnalyzerAPIError(
                (
                    "API responded a 404 error, package name '{}' is probably "
                    "invalid or not available on Pypi."
                ).format(name),
                http_status=404
            )

        # In case we have an error status that is not taken in charge before
        response.raise_for_status()

        return response

    def get_save_or_request(self, name, filename, method, label):
        """
        Helper to search for a save before making request if there is none.

        Arguments:
            name (string): The package name to search for.
            filename (string): Filename to write save. It should include the label to
                ensure they won't overwrite each other.
            method (callable): Callable that will perform a request to get JSON
                payload. The callable is expected to accept a single argument which is
                a package name to request.
            label (string): Label of informations kind. Commonly it is ``detail`` or
                ``releases``.

        Returns:
            dict: Returned payload from API or from stored save.
        """
        logger.debug("Get package {label} for '{name}'".format(
            label=label,
            name=name or "Unknow"
        ))

        # Mostly impossible to be there but just in case there is an unexpected issue
        if not name:
            raise AnalyzerError("Package without name can not be requested.")

        # Build expected save file name if save is enabled
        save_file = None
        if self.savedir:
            save_file = self.savedir / filename

        # Return save if it exists
        if save_file and save_file.exists():
            logger.debug("Loading data from save")
            return json.loads(save_file.read_text())

        # Use given method name to request payload from API
        response = method(name)

        logger.debug("[{status}] API response from {url}".format(
            status=response.status_code,
            url=response.url.split("?")[0],
        ))
        output = response.json()

        # Build save file if save is enabled
        if self.savedir:
            logger.debug("Writing save: {}".format(save_file))
            save_file.write_text(json.dumps(output, indent=4))

        return output

    def get_distribution_version(self, package_name, filename):
        """
        Parse release distribution filename to extract version.

        This won't be 100% compatible with all package name legacy that were allowed on
        Pypi in the past.

        Arguments:
            package_name (string): The package name. Used for disambiguation on some
                filename syntax to help parser.
            filename (string): A release distribution filename.

        Returns
            tuple: Respectively the extracted version and discovered distribution type.
                In case of parser failure or Version coercing failure, it will return a
                null value and string ``invalid`` and log a debug message.
        """
        try:
            name, version, dist_type = parse_filename(
                filename,
                project_hint=canonicalize_name(package_name),
            )
        except UnparsableFilenameError:
            msg = (
                "Release distribution filename can not be parsed correctly and will "
                "be ignored: {filename}"
            )
            logger.debug(msg.format(filename=filename))
            return None, "invalid"

        try:
            version = Version(version)
        except InvalidVersion:
            msg = (
                "Ignored invalid version number '{version}' for package '{name}'"
            )
            logger.debug(msg.format(name=package_name, version=version))
            return None, "invalid"

        return version, dist_type

    def format_releases_payload(self, package_name, payload, environment=None):
        """
        Format package release response payload to an useful one.

        Found releases are filtered on the following :

        * If ``python_version`` is given in environment and release define a
          ``requires-python`` value, the first must be allowed by the latter;
        * Yanked releases are ignored;
        * Distribution format must be allowed in attribute
          ``RequirementsAnalyzerallowed_distribution_formats`` else the release is
          ignored;
        * Pre releases and development releases are ignored;
        * If a release has a version that has already be stored from a previous
          analyzed release, only the oldest release is keeped, there cannot be multiple
          release for a same version;

        Arguments:
            package_name (string):
            payload (dict): The package releases payload as returned from Legacy API
                endpoint. We just use the ``files`` item from this dictionnary.

        Keyword Arguments:
            environment (dict):

        Returns:
            iterator: Iterate the releases that passed through filters. Each release
            is a dict like: ::

                {
                    "number": str,
                    "version": Version,
                    "dist_type": str,
                    "requires_python": str,
                    "published_at": Datetime,
                }

        """
        environment = environment or {}

        # Init registry of collected releases
        releases = {}

        for item in payload["files"]:
            # Extract version and type from filename
            version, dist_type = self.get_distribution_version(
                package_name,
                item["filename"]
            )

            # Filter python requirement against environment if given
            if (
                item["requires-python"] and environment.get("python_version")
            ):
                python_version = Version(environment.get("python_version"))
                if not SpecifierSet(item["requires-python"]).contains(python_version):
                    continue

            # Only store allowed types, not yanked and only the oldest version
            if (
                version
                and dist_type in self.allowed_distribution_formats
                and not item["yanked"]
            ):
                # Ignore release with pre, dev and post types
                if (
                    version.is_postrelease
                    or version.is_prerelease
                    or version.is_devrelease
                ):
                    continue

                published_at = parse_pypi_date(item["upload-time"])

                # Store new version in releases
                if str(version) not in releases:
                    releases[str(version)] = published_at
                # If version is older than stored one, overwrite it in registry
                elif published_at < releases[str(version)]:
                    releases[str(version)] = published_at
                # If version is newer, ignore it
                elif published_at >= releases[str(version)]:
                    continue

                yield {
                    "number": str(version),
                    "version": version,
                    "dist_type": dist_type,
                    "requires_python": item["requires-python"],
                    "published_at": published_at,
                }

    def get_package_data(self, source, name, environment=None):
        """
        Get package detail and releases information.

        Arguments:
            source (string): The requirement source. This is only used in message in
                case of error.
            name (string): The package name to search for.

        Keyword Arguments:
            environment (dict): Optionnal dictionnary of environment variables to use
                for marker resolution and release triage.

        Returns:
            dict: A dictionnary that contain all useful package informations (detail
            and releases).
        """
        logger.info("Processing package: {name}".format(
            name=name or "Unknow"
        ))

        if not name:
            raise AnalyzerError(
                "Package without name can not be requested: {}".format(source)
            )

        # First get the package detail
        output = self.get_save_or_request(
            name,
            "{}.detail.json".format(name),
            self.endpoint_package_detail,
            "detail",
        )
        # Then add released versions into detail data
        output["versions"] = list(
            self.format_releases_payload(
                name,
                self.get_save_or_request(
                    name,
                    "{}.releases.json".format(name),
                    self.endpoint_releases_detail,
                    "releases",
                ),
                environment=environment
            )
        )

        return output

    def get_package_urls(self, data):
        """
        Get the relevant URLs from package metadatas.

        The ``project_urls`` item from package metadatas is not normalized
        enough to quickly get relevant infos so here we try to do so.

        Arguments:
            data (dict): Dictionnary of package informations as returned from
            ``Analyzer.get_package_data()``.

        Returns:
            dict: A dictionnary that contains useful URLs.
        """
        informations = data.get("info") or {}
        urls = informations.get("project_urls") or {}

        # Try to get repo url from the first found common names
        repository_url = None
        elligible_repo_url_names = ["repository", "source", "source code"]
        for name, value in urls.items():
            if name.lower() in elligible_repo_url_names:
                repository_url = value
                break

        return {
            "package": informations.get("package_url"),
            "repository": repository_url,
        }

    def get_latest_specified_release(self, specifiers, releases):
        """
        Get the latest release that match given specifier on given release list.

        Pre releases are always ignored.

        Arguments:
            specifiers (packaging.SpecifierSet): A specifier set to match against
                releases.
            releases (list): List of dict for package releases as built from
                ``RequirementsAnalyzer.get_package_data()``.

        Returns:
            dict: Return the dictionnary of the highest release version that
            matched specifier set. If no release has matched, returns None.
        """
        release_index = {item["version"]: item for item in releases}

        # Get a list of releases matching specifier and sort it in ascendant order
        # using natural sorting capability of Version object
        matched = sorted(
            specifiers.filter(
                [item["version"] for item in releases],
                prereleases=False
            ),
        )

        if not matched:
            return None

        # Latest release is the highest version one
        return release_index[matched[-1]]

    def get_version_lateness(self, target, versions):
        """
        Compute version lateness for a given version target.

        Lateness is only about the versions higher than targeted version and that are
        not build releases or pre releases.

        Arguments:
            target (string or packaging.version.Version): The targeted version
                to check against package released versions. If a string it will be
                coerced to a ``Version`` object.
            versions (list): List of dictionnaries (as computed from
                ``complete_package_informations()``) for all existing release versions.

        Returns:
            list: A list of tuples for all existing version higher
                than given target release version. Tuple first item is the version
                number (as a ``Version`` object), second item is its release publishing
                datetime and third item is the timedelta from current version to the
                latest one.
        """
        return [
            (
                str(item["version"]),
                item["published_at"],
                self.now_date - item["published_at"],
            )
            for item in versions
            if item["version"] > target
        ]

    def complete_package_informations(self, requirement, environment=None):
        """
        Set scrapped informations for a ``PackageRequirement`` object.

        Commonly, PackageRequirement object given to this method comes from
        ``RequirementsParser.parse_requirements()`` which only care about parsing
        requirement line (to get name, specifier, url, etc..). And this method exists
        to complete PackageRequirement object with informations from API.

        Arguments:
            requirement (PackageRequirement): The package object where to complete
                informations.

        Keyword Arguments:
            environment (dict): Optionnal dictionnary of environment variables to use
                for marker resolution and release triage.

        Returns:
            PackageRequirement: The package object.
        """
        # Proceed only for correctly parsed requirement
        if requirement.status == "parsed":
            data = self.get_package_data(
                requirement.source,
                requirement.name,
                environment=environment,
            )
            urls = self.get_package_urls(data)

            requirement.status = "analyzed"
            requirement.pypi_url = urls["package"]
            requirement.repository_url = urls["repository"]

            # Get all elligible releases
            versions = sorted(data["versions"], key=itemgetter("version"))

            # Resolve requirement specifier against available releases
            resolved = self.get_latest_specified_release(
                requirement.specifier,
                versions
            )

            # Fill resolved version info for requirement source
            if resolved:
                requirement.resolved_version = resolved["version"]
                requirement.resolved_published = resolved["published_at"]
            # Mark requirement that can be resolved from available releases
            else:
                requirement.status = "unresolved"

            # Highest (by version) release
            requirement.highest_version = versions[-1]["version"]
            requirement.highest_published = versions[-1]["published_at"]

            # Compute version lateness if a version has been given
            if requirement.resolved_version:
                requirement.lateness = self.get_version_lateness(
                    requirement.resolved_version,
                    versions
                )

        return requirement

    def inspect(self, requirements, path=None, environment=None, strict=False,
                basepath=None):
        """
        Inspect given requirements to collect their informations.

        Arguments:
            requirements (string or Path): Either a Path object for a file to open or
                directly requirements content as a string or a list of
                PackageRequirement objects. If it is a list of PackageRequirement
                objects, ``path`` should be given to have the right item origins.

        Keyword Arguments:
            path (Path): Path of requirement file if available. This is used to avoid
                circular references and must be an absolute path.
            environment (dict): Optionnal dictionnary of environment variables to use
                for marker resolution and release triage. If environment include
                ``python_version`` item, it will be assumed to be the project Python
                version and will be added to the project statistics.
            strict (boolean): If True only the valid requirements (see
                ``dependency_comb.models.package.PackageRequirement.is_valid``) are
                returned. Default is False, all requirements are returned and you need
                to check their status yourself if needed.
            basepath (Path): A directory path where to search for requirement
                inclusions (directive ``-r foo.txt``) from requirements file.

        Returns:
            iterator: Iterator of PackageRequirement objects computed for given
            requirements. Once iterator has been consumed, some statistics will be
            available in ``RequirementsAnalyzer.statistics`` attribute.
        """
        environment = environment or {}

        resolved_basepath, parsed_requirements = self.parse_requirements(
            requirements,
            path=path,
            environment=environment,
            basepath=basepath,
        )

        # Init statistics registry
        self.statistics = {
            "creation_date": self.now_date,
            "packages": {
                "analyzed": 0,
                "duplicated": 0,
                "invalid": 0,
                "lates": 0,
            },
            "project": {
                "status": "unknow",
                "python_version": environment.get("python_version"),
            }
        }

        # Use chunks if enabled else the whole list in a single batch
        if self.api_chunk:
            chunks = list(split_to_chunks(parsed_requirements, self.api_chunk))
        else:
            chunks = [parsed_requirements]

        # Enumarate packages
        for i, chunk in enumerate(chunks, start=1):
            for item in chunk:
                # Perform requests (or save get) to complete package information from
                # API
                pkginfos = self.complete_package_informations(
                    item,
                    environment=environment
                )

                # No matter the 'strict' option, we only append valid packages to
                # statistics
                if pkginfos.is_valid:
                    self.statistics["packages"]["analyzed"] += 1

                    if pkginfos.lateness:
                        self.statistics["packages"]["lates"] += 1
                elif pkginfos.status == "duplicated":
                    self.statistics["packages"]["duplicated"] += 1
                else:
                    self.statistics["packages"]["invalid"] += 1

                # Yield the package if valid or if strict is disabled
                if not strict or (strict and pkginfos.is_valid):
                    yield pkginfos

            # Apply possible pause time before processing a new chunk
            if self.api_pause and i < len(chunks):
                logger.debug("Making pause of {} second(s)".format(self.api_pause))
                time.sleep(self.api_pause)

            # Compute package total
            self.statistics["packages"]["total"] = (
                self.statistics["packages"]["analyzed"]
                + self.statistics["packages"]["invalid"]
                + self.statistics["packages"]["duplicated"]
            )

            # Default project status
            self.statistics["project"]["status"] = "healthy"
            self.statistics["project"]["incidents"] = []

            incidents = set()

            if self.statistics["packages"]["lates"]:
                incidents.add("late")

            if self.statistics["packages"]["duplicated"]:
                incidents.add("duplicate")

            if self.statistics["packages"]["invalid"]:
                incidents.add("invalid")

            # Update project status according to final stats
            if incidents:
                self.statistics["project"]["incidents"] = sorted(incidents)

                self.statistics["project"]["status"] = "warning"
                if "invalid" in incidents:
                    self.statistics["project"]["status"] = "critical"
