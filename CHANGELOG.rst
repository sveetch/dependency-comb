
=========
Changelog
=========

Development
***********

* Old 'cache' system now becomes the 'save' system;
* Use 'requests.Session' instead of making a brand new connection for each request;
* Use 'requests-cache' when cache is enabled;
* Gathered 'report' command options per topic for the rich-click interface. Click on
  its own don't have this feature;
* Report command do not mute anymore the other involved libraries logs (urllib3,
  requests-cache);


Version 0.6.2 - 2026/12/24
**************************

* Now a requirement which specify an unexisting version (not available in releases from
  Pypi) is considered as invalid;
* Improved formatters internal to remove an useless loop on data;
* Added missing "Origin" column in failures table from Rich formatter;
* Renamed 'build_errors_table' to 'build_failures_table';
* Renamed 'RequirementParser' to 'RequirementsParser';
* Renamed 'DependenciesAnalyzer' to 'RequirementsAnalyzer';
* Project statistics from report now have possible status 'healthy', 'warnings',
  'critical' and added statistic item 'incidents';


Version 0.6.1 - 2026/12/21
**************************

* Updated documentation for better structure and more explanations;
* Removed 'humanize' library that was causing issue with our large Python support;
* Implemented a version of the Django 'timesince' function to replace 'humanize';
* Updated formatter built dumps with 'timesince' instead of 'replace', this should
  close issue #12;
* Removed PackageRequirement attributes ``highest_delta`` and ``resolved_delta`` since
  we don't use them anymore;
* Ensured RequirementParser is working well with inclusions with absolute path;
* Usage of Rich can be disallowed with variable environment ``COMB_RICH_DISALLOWED``,
  when its value is ``true``, Rich will be assumed as disabled, no matter it has been
  installed or not;
* Usage of Rich-click can be disallowed with variable environment
  ``COMB_RICHCLICK_DISALLOWED``, when its value is ``true``, Rich-click will be assumed
  as disabled, no matter it has been installed or not;
* Added support of variable environment ``COMB_RICH_DISALLOWED`` and
  ``COMB_RICHCLICK_DISALLOWED`` to disallow usage of respectively Rich and Rich-click;
* Fixed internal issue when sorting release from their version, previously a version
  "1.12" was considered inferior to "1.9" or even "1.2". Now sorting is accurate on
  version order and this should improve reporting results;
* Restructured report "Analyzed" table for better readability;
* Added 'loose' and 'specifier' fields to base formatter internal payload for analyzed;
* Fixed analyzer to use possible given environment when collecting package releases;
* Removed useless method 'get_package_releases' from 'DependenciesAnalyzer';
* Included requirement 'source' value in error message when
  'DependenciesAnalyzer.package_data' receive an empty name (which should never occur
  practically);


Version 0.6.0 - 2026/12/04
**************************

A great refactoring to improve internal data workflow, better core API and clean
useless things.

* Time delta period between a date and current date is no longer computed from
  formatter. Analyzer is doing it and set value into new attributes 'xxx_delta';
* Now the method 'DependenciesAnalyzer.inspect()' compute some statistics about package
  and project;
* RequirementPackage class is now a dataclass and considered as a model object;
* The RequirementPackage now contains the line number where it have been found from
  requirements parsing. And if requirements comes from a file it is stored as the
  'origin', the requirements parsed from a string will have a null origin;
* Removed CSV format since this format is not suitable for multiple tables;
* Removed commands ``analyze`` and ``format`` because they do not bring any added value
  compared to ``report`` and so complicated development for nothing;
* Refactored tests and data fixtures to be simpler and more coherent;
* Removed useless feature in formatter that allowed to read content from string and
  file, now only a list of PackageRequirement is supported;
* Analyzer inspection now collect some statistics;
* Duplicate requirements are now statued explicitely and listed apart in their own
  table;
* Dropped Analyzer argument ``logger``, now the analyzer get the logger object simply
  from ``logging.getLogger()``;
* Fixed ``report`` command help to display correctly with both click and rich-click;
* Changed inclusion path resolving from parser so even inclusion paths out of basepath
  are well resolved;
* Fixed analyzer to correctly parse release distribution filename used to get release
  version and date. The previous parser was too naive and leaded to wrong versions and
  invalid report results, now we use an utility function from ``pypi-simple``;
* Changed ``RequirementParser.parse_requirements()`` to automatically resolve basepath
  if not given but path was given.

Known issues:

* Test suites are failing with Tox because of issue:
  https://github.com/sveetch/dependency-comb/issues/12


Version 0.5.1 - 2026/11/06
**************************

Minor fix version without any changes.

* Fixed package specifiers for support Python versions;
* Cleaned changelog from todo list;


Version 0.5.0 - 2026/11/06
**************************

Major version to upgrade Python support, fix many issues and some minor features. No
breaking changes here.

* Added templates for Github issues;
* Fixed issue with packages that don't define anything in ``project_urls``;
* Fixed again data fixtures for some delta date changes;
* Fixed JSONFormatter that was not forgotting 'with_failures' argument;
* Reworked Formatter to properly manage when success and failures parts are empty,
  fix #11;
* Changed Rich formatter so the table is not restrained to its panel container and
  package 'name' display are never truncated in analyzes, fix #7;
* Fixed requirement line parser to ignore comment part, fix #6;
* Fixed requirement parser to raise error when there is circular reference in
  included requirement files, fix #4;
* Renamed command from ``dependency_comb`` to ``dependency-comb``, fix #1;
* Upgraded official Python support up to 3.14;
* Updated Tox configuration to match Python support and optional Rich;
* Restructured test data fixtures files;
* Added 'rich-click' to extra requirement 'rich' so the command interface has some
  display improvements when the Rich stack is available;
* Added basic compatibility module for when rich and rich-click are available or not;
* Invalid version number found from Analyzer are now logged with 'debug' status instead
  of previously 'warning';


Version 0.4.0 - 2024/11/03
**************************

* Modified analyzer to use **Pypi API** instead of Libraries.io API;
* There is no need anymore for an API key and commands have been modified to remove the
  ``filekey`` argument;
* Fixed RST formatter that failed when asked for failures but there was none;
* Added new argument ``--chunk`` on analyze and report commands. It defines the
  amount of requirements to process before pausing;
* Added optional Rich formatter;
* Added JSON formatter;
* Added CSV formatter;
* Format and Report commands now includes failures table by default, it can still be
  disabled with option ``--no-failures``;
* Updated script to freeze local dependencies;


Version 0.3.0 - 2024/08/27
**************************

* Implemented Pip inclusion directive (aka ``-r dev.txt``) and added a test for it;
* Added commandlines:

  * ``analyze`` to analyze requirements and output a JSON of computed informations;
  * ``format`` to format JSON output from ``analyze`` to RestructuredText tables;
  * ``report`` which merge behaviors of ``analyze`` and ``format`` in a single shot
    without to pipe commands between them;

* Covered everything with tests;
* Covered current version with documentation;


Version 0.2.0 - 2024/07/14
**************************

Added working version of requirement analyzer, parser and package model with
commandline and tests.


Version 0.1.0 - Not released
****************************

First commit with proof of concept with Libraries.io, requests and packaging.
