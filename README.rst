.. _Python: https://www.python.org/
.. _Click: https://click.palletsprojects.com
.. _requests: https://requests.readthedocs.io
.. _tomli: https://github.com/hukkin/tomli
.. _requests-cache: https://requests-cache.readthedocs.io
.. _packaging: https://packaging.pypa.io
.. _Pypi API: https://warehouse.pypa.io/api-reference/index.html
.. _tabulate: https://pypi.org/project/tabulate/
.. _colorlog: https://pypi.org/project/colorlog/
.. _rich: https://rich.readthedocs.io/
.. _rich-click: https://github.com/ewels/rich-click
.. _pypi-simple: https://github.com/jwodder/pypi-simple


===============
Dependency comb
===============

This tool will read given project Python requirements and check packages informations
to build a report about project lateness and related packages activities.

Analyze is performed using informations from `Pypi API`_ and can be formatted to various
formats (JSON, ReStructuredText, Rich).

This is commonly used when auditing an existing project to know about its dependencies
states.


Dependencies
************

* `Python`_>=3.8;
* `click`_>=8.0;
* `colorlog`_>=6.8.2;
* `packaging`_>=24.0;
* `pypi-simple`_>=1.7.0;
* `requests`_>=2.32.3;
* `requests-cache`_>=1.4.0;
* `tabulate`_>=0.9.0;
* `tomli`_ for Python<3.11;
* `rich`_>=13.6.0 (optional);
* `rich-click`_>=1.9.9 (optional);


Links
*****

* Read the documentation on `Read the docs <https://dependency-comb.readthedocs.io/>`_;
* Download its `PyPi package <https://pypi.python.org/pypi/dependency-comb>`_;
* Clone it on its `Github repository <https://github.com/sveetch/dependency-comb>`_;


Credits
*******

Logo vector and icon by `SVG Repo <https://www.svgrepo.com>`_.
