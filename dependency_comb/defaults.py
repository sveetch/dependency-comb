# Allowed format for requirement distribution format
ALLOWED_DISTRIBUTION_FORMATS = (
    "dumb",
    "egg",
    "msi",
    "rpm",
    "sdist",
    "wheel",
    "wininst",
)

# Time in seconds for pause between processed chunks
API_PAUSE = 1

# Length of items per analyze chunk
API_CHUNK = 20

# Request time in seconds
API_TIMEOUT = 15

# Cache expiration time in seconds
CACHE_EXPIRE = 3600

# Path for cache file, relatively to the user or current directory
CACHE_RELATIVE_FILEPATH = "~/.cache/comb-cache.sqlite"

# Endpoint URL for package detail
PACKAGE_DETAIL_ENDPOINT = "https://pypi.org/pypi/{name}/json"

# Endpoint URL for package releases list
PACKAGE_RELEASES_ENDPOINT = "https://pypi.org/simple/{name}/"

# Display label for PackageRequirement status
PACKAGE_STATUS_LABELS = {
    "analyzed": "Analyzed package informations",
    "duplicated": "Duplicate package requirement",
    "invalid": "Invalid syntax",
    "parsed": "Parsed requirement syntax",
    "marker-reject": "Rejected by marker evaluation against given environment",
    "unknown": "Unexpected failure",
    "unresolved": "Requirement can not be resolved to an available release",
    "unsupported-argument": "Unsupported Pip argument",
    "unsupported-localpath": "Local package is not supported",
    "unsupported-url": "Direct package URL is not supported",
}

# PackageRequirement status considered as valid
PACKAGE_VALID_STATUSES = ("parsed", "analyzed")

# Filename for project configuration
CONFIG_PROJECT_FILENAME = "pyproject.toml"

# Required section for Comb options in config
CONFIG_TOML_SECTION = "[tool.dependency_comb]"

# Path to Comb options (which must coincide with TOML section)
CONFIG_SECTION_PATH = ("tool", "dependency_comb")

# Filename for user configuration
CONFIG_USER_FILENAME = "dependency-comb.toml"
