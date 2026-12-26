"""
Expose a 'click' module that can be 'rich-click' if allowed and installed else fallback
to use original 'click' module.

* RICH_CLICK_ENABLED: Will be true only if 'rich-click' is installed;
* ABORT_ENDING: Ending character of 'click.Abort()' change depending 'rich-click' is
  available or not;
* If the environment variable ``COMB_RICHCLICK_DISALLOWED`` is set to ``true``,
  rich-click is not allowed and we consider it as disabled, no matter it is installed
  or not;
"""
from os import getenv


# The environment variable name to disallow Rich-click usage (with value 'true')
RICHCLICK_DISALLOW_ENVVAR = "COMB_RICHCLICK_DISALLOWED"


# If rich-click is allowed, try to import it
if getenv(RICHCLICK_DISALLOW_ENVVAR, default="").strip().lower() != "true":
    try:
        import rich_click as click  # noqa: F401,F403
    except ImportError:
        import click  # noqa: F401,F403
        RICH_CLICK_ENABLED = False
        ABORT_ENDING = "!"
    else:
        RICH_CLICK_ENABLED = True
        ABORT_ENDING = "."
# rich-click is not allowed, assume it as disabled
else:
    import click  # noqa: F401,F403
    RICH_CLICK_ENABLED = False
    ABORT_ENDING = "!"


def richclick_only(**kwargs):
    """
    Returns given keyword arguments only when rich-click is enabled.

    Arguments:
        **kwargs: Options that are only supported from 'rich-click'.

    Returns:
        dict: A dict of given options from kwargs if rich-click is enabled else
        return an empty dict.
    """
    if RICH_CLICK_ENABLED is True:
        return kwargs

    return {}
