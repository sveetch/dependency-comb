.. _Pypi API: https://docs.pypi.org/api/

.. _analyze_intro:

=======
Analyze
=======

Analyze will resolve requirements to their expect version and compute lateness.


.. _analyze_lateness:

Lateness
********

This describes the number of versions a requirement is missing against available
releases and the period time between the resolved requirement version against the last
available release.

Consider the ``foo`` package has the following releases available on Pypi:

* 0.0.1;
* 0.2.0;
* 1.0.0;

If your requirement is ``foo``, it is considered to use the last release, so it will be
resolved as ``foo==1.0.0``, therefore there is no lateness. It would be the same result
with requirement ``foo==1.0.0`` or ``foo>=1.0.0``.

If your requirement is ``foo<0.2.0``, it it will be resolved to ``foo==0.0.1`` because
it is the latest possible release for the specifier ``<0.2.0``, therefore the
requirement is missing two available releases and this will be the lateness value (``2``).

When the lateness of resolved version is computed, a time delta is also computed between
resolved release and latest available release.

.. _analyze_depth:

Depth
*****

Comb only care of the requirements it has been given explicitely, it won't collect and
process the dependencies of the requirements.

If a requirement ``Foo==1.0`` is defined and another requirement named ``Bar`` defines
``Foo==2.0`` in its package dependencies, Comb won't know it and ``Foo==1.0`` will still
be used.

.. Hint::
    Although Comb analyze works well with unresolved requirements files,
    it works better with trusted requirements like frozen requirements from an
    installed project.


.. _analyze_releases:

Releases
********

All releases information from a package are fetched from Pypi API and will be used to
build a list of its available releases.

Not all published releases are collected:

* If ``python_version`` is given in :ref:`environment_intro` and a release define a
  ``requires-python`` value, the version from :ref:`environment_intro` must be allowed
  by the release requirement;
* Yanked releases are ignored;
* Distribution type must be either "dumb", "egg", "msi", "rpm", "sdist", "wheel" or
  "wininst" else the release is ignored;
* Post release, Pre releases and Development releases are ignored;
* If a release has a version that is already stored from a previous analyzed release,
  only the oldest release is keeped, there cannot be multiple release for a same
  version;


.. _analyze_api:

API
***

Dependency comb use the `Pypi API`_ to get packages informations.

The API is very fast and resilient but we try to be gentle so the
analyze is done with chunks. And every chunk contains an amount of requirements to
analyze then makes a short pause.

The default values for the amount or requirements and pause time (in seconds) has been
made for a reasonable usage. You may configure it differently for faster execution but
please be nice with the API.

.. Note::
    The commands have a ``--cachedir`` argument to store these informations and avoid
    performing the same requests on consecutive command executions.

    This is useful if you are debugging your project requirements but be aware
    that there is no way to manage cache persistence life except removing the cache files.

During analyze, all parsed and valid requirements will trigger one request for their
package detail (taken from its latest release with the
`JSON API <https://docs.pypi.org/api/json/>`_) and one request to get package releases
(with the `Index API <https://docs.pypi.org/api/index-api/>`_).
