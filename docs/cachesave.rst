.. _requests: https://requests.readthedocs.io
.. _requests-cache: https://requests-cache.readthedocs.io

.. _cachesave_intro:

======================
Request cache and save
======================

.. _cachesave_cache:

Cache
*****

The request cache is managed with `requests-cache`_ on top of the library `requests`_.

Expiration
----------

Everytime a request is processed, the cache will be used to find a previously stored
identical request that is not expired. You can set a specific expiration time in
seconds with the option ``--cache-expire``, this is not retroactive on requests that
have already been stored.

Disable
-------

Cache is enabled on default and you can disable it explicitely with the option
``--no-cache``.

Storage
-------

The cache is stored in a SQLite database in a file, the default path for this file is
``.cache/comb-cache.sqlite`` that will be created in your used directory (or you
current directory if your user directory can not be resolved). You can define a
custom file path with the option ``--cache-filepath``.

Cleaning
--------

Finally, you can remove the full cache data with the option ``--clean-cache``, the
cache file will be removed before starting analyze so it will start with a blank new
cache.


.. _cachesave_save:

Save
****

The request save is a simple system that store every requests as JSON files in a
directory.

Opposed to cache, a save won't never be updated. It means a previously saved
request for the requirement ``Django`` at the time of the release 6.1 will always
resolve to this release, even if the release 7.0 exists with an another identical
analyze.

However a request that have not already be saved would be created.

Enable
------

The save is disabled on default and you can enable it with the option ``--savedir``
which expect a directory path that will be created and fulfilled with JSON files.

Cleaning
--------

Finally, you can remove all saves with the option ``--clean-save``, the
*save* directory will be removed before starting analyze so it will start with a blank
save directory.

Size
****

Obviously, the more requirements you have, the more cache or save size will grow.

A big project analyzed with around 140 requirements, including big packages like Django,
numpy, Pillow and more, get a cache or save around a total of 120Mo.

However if the cache or save is shared through many projects, the size is expected to
grow less because it is likely those projects share many packages that won't have
to be stored again.

