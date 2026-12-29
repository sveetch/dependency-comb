.. _parse_intro:

=====
Parse
=====

The parser will read and parse the requirements lines and may even follows
:ref:`parse_includes`.

Requirement parsing is done with `packaging library <https://packaging.pypa.io/>`_
which follows `PEP 425 <https://peps.python.org/pep-0425/>`_.

.. _parse_includes:

Requirements include
********************

A requirement file can include other requirement files using option ``-r ...``: ::

    -r foo.txt
    -r foo/bar.txt
    -r ../ping/pong.txt
    -r /home/zip/zap.txt

.. Note::
    Relative requirement file paths are resolved either:

    * From the main requirement file path;
    * Or from your current position path if you given requirements from standard input.

If ``foo.txt`` includes ``bar.txt`` and ``bar.txt`` includes ``foo.txt``, the
``report`` command stops and reports a circular reference. It shows both paths
relative to the directory containing the main requirements file. For example,
``../shared.txt`` refers to a file in the parent directory.

.. _parse_marker:

Marker expression
*****************

`Marker <https://packaging.pypa.io/en/stable/markers.html>`_ expression is supported
in a requirement definition but is only evaluated if :ref:`environment_intro` is given.

Without any environment
-----------------------

If environment is not given all markers are just ignored and the requirement is
considered valid.

As an example the following requirement line is always valid: ::

    foo ; python_version < '2.7'


With an environment
-------------------

As an example with the following requirement line: ::

    foo ; python_version < '2.7'

And with the following environement: ::

    {
        "python_version": "3.13",
    }

Marker would be rejected and ``foo`` will be assumed as a parsing failure with the
status ``marker-reject``.

But with the following environement: ::

    {
        "python_version": "2.6",
    }

Marker would be accepted and ``foo`` will be assumed as valid.


.. _parse_duplicated:

Duplicated requirements
***********************

Sometime a Requirement file may defined multiple the same package requirement multiple
times.

When Dependency comb encounter this it will parse all of them but retain only
one requirement and its specifier will be updated to merge all encountered specifiers,
if they are compatible. If they are not compatible, they are considered *unsatisfiable*
and this will raise a conflict error.

Consider the following Requirement file: ::

    Django
    foobar
    Django>=4.2
    Django<6.0

Parser will retain the requirement ``Django`` with specifier ``>=4.2,6.0``.

But it Requirement file was including also the line ``Django==1.0`` or ``Django>=6.1``,
there is a conflict.

Finally, duplicated package requirement lines are stored in a specific table that is
included in report to help you to remove them.


.. _parse_unsupported:

Unsupported requirement syntax
******************************

An unsupported syntax will just make a requirement assumed as a failure.

Distribution from an URL
    Because we cannot determine the package name to get its info from pypi.

    Sample: ::

        ./downloads/foobar-1.9.2-cp34-none-win32.whl

Local distribution paths
    For the same reason than *Distribution from an URL*.

    Sample: ::

        https://foo.bar/downloads/foobar-1.9.2-cp34-none-win32.whl

Requirement File options
    `Requirement file options <https://pip.pypa.io/en/stable/reference/requirements-file-format/#supported-options>`_
    are not supported except for ``-r`` (:ref:`parse_includes`).

Invalid syntax
    A package name and version specifier must be valid with
    `packaging requirements <https://packaging.pypa.io/en/stable/requirements.html>`_.
    If requirement specified version is valid but have old versions with invalid
    version format, these version will be ignored. If requirement specified version is
    invalid it will be assumed as a failure.

.. Hint::
    URL and path may work if you prefix them with the package name like ``name @ URL``
    but the ``name`` should exist on Pypi and version is still be resolved from Pypi
    releases, not from the URL.
