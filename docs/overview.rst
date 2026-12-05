.. _Pypi API: https://warehouse.pypa.io/api-reference/index.html

.. _overview_intro:

========
Overview
========

.. _overview_how:

How it works
************

The full process of a report with command ``report`` is:

#. :ref:`parse_intro` the given requirements;
#. :ref:`analyze_intro` the valid parsed requirements;
#. :ref:`format_intro` analyze into a report;

Analyzed project does not need to be installed because we only work with requirements
and only need about packages information from `Pypi API`_.


.. _overview_demo:

Demonstration
*************

With the following requirements file ``complete.txt``:

.. include:: ../tests/data_fixtures/requirements/complete.txt
    :code: text

We can build a report like this: ::

    dependency_comb report complete.txt

This will print the following output:

.. include:: ../tests/data_fixtures/formatted/complete_all.rst
    :code: text

.. Note::
    The timedelta here have been computed after an analyze done 25 July 2024.

Also you will have a lots of logging messages about processing, you may mute it with
a command option see :ref:`cli_logging`.

The following sections are the included RestructuredText output samples from before.

.. include:: ../tests/data_fixtures/formatted/complete_all.rst
