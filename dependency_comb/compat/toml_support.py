"""
Import 'tomllib' module from Python builtins for Python>=3.11 and fallback to use
'tomli' for Python<3.11, as it should be installed from package setup.

Finally we expose a 'tomllib' module that is working identically.
"""
import sys

if sys.version_info >= (3, 11):
    import tomllib  # noqa: F401,F403
else:
    import tomli as tomllib  # noqa: F401,F403
