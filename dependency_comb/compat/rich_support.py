"""
Try get 'rich' module, expose either the true 'rich' module if available else it will
be a null value.

* RICH_ENABLED: Will be true only if 'rich' is installed;
* rich: The rich exposed module will be null if Rich is disabled;
* If the environment variable ``COMB_RICH_DISALLOWED`` is set to ``true``,
  Rich is not allowed and we consider it as disabled, no matter it is installed
  or not;
"""
from os import getenv


# The environment variable name to disallow Rich usage (with value 'true')
RICH_DISALLOW_ENVVAR = "COMB_RICH_DISALLOWED"


# If Rich is allowed, try to import it
if getenv(RICH_DISALLOW_ENVVAR, default="").strip().lower() != "true":
    try:
        import rich  # noqa: F401,F403
    except ImportError:
        RICH_ENABLED = False
        # Set null value onto module name so it can be imported without error
        rich = None
    else:
        RICH_ENABLED = True
# Rich is not allowed, assume it as disabled
else:
    RICH_ENABLED = False
    # Set null value onto module name so it can be imported without error
    rich = None
