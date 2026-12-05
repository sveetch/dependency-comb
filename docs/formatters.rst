.. _RST grid tables: https://www.sphinx-doc.org/en/master/usage/restructuredtext/basics.html#tables
.. _Rich: https://rich.readthedocs.io/

.. _format_intro:

======
Format
======

A report can be formatted in different formats and the default one will depend from
if you have installed Dependency comb with or without **Rich**. Without Rich, the
**RestructuredText** format is the default one.

.. _format_rst:

RestructuredText
****************

It will output report as `RST grid tables`_ that you can include in your RST documents.

Example
-------

.. include:: ../tests/data_fixtures/formatted/complete_all.rst
    :code: rst


Rich
****

It will output report with `Rich`_ library.

This is an optional format if you installed Dependency-comb with the ``rich`` feature,
see :ref:`install_intro` document. If ``rich`` is not listed in available formats in
commands then you didn't installed Rich.

.. Note::
    The example will look better in a terminal than on this HTML page where characters
    don't display well and example has been saved without terminal colors.

Example
-------

.. include:: ../tests/data_fixtures/formatted/complete_all.rich
    :code: text


JSON
****

It will output report in a JSON structure.

Example
-------

.. include:: ../tests/data_fixtures/formatted/complete_all.json
    :code: text

