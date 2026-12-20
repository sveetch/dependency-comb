.. _environment_intro:

==================
Python environment
==================

Comb can use a definition of a Python environment when working on requirements
(alike with :ref:`parse_marker` evaluation or when sorting :ref:`analyze_releases`).

However it won't do it automatically since the environment is related to the project
you are analyzing which can be different from the environment where is running Comb
(like with a global install), so you will have to provide it yourself.

The command :ref:`cli_cmd_report` allow to give an environment from a JSON file with
option ``--env``. Here is a concrete sample of common variables: ::

    {
        "implementation_name": "cpython",
        "implementation_version": "3.13.3",
        "os_name": "posix",
        "platform_machine": "x86_64",
        "platform_release": "6.14.0-37-generic",
        "platform_system": "Linux",
        "platform_version": "#37-Ubuntu SMP PREEMPT_DYNAMIC Fri Nov 14 22:10:32 UTC 2025",
        "python_full_version": "3.13.3",
        "platform_python_implementation": "CPython",
        "python_version": "3.13",
        "sys_platform": "linux"
    }

The most useful variable is ``python_version`` that is commonly used in package
requirements to filter out incompatible versions.

The `packaging library <https://packaging.pypa.io/>`_ have a simple function
`default_environment <https://packaging.pypa.io/en/stable/markers.html#packaging.markers.default_environment>`_
to retrieve the environment of your project.

With the Python interpreter of your project and 'packaging' installed you could use
something like this to get it: ::

    >>> import json
    >>> from packaging import markers
    >>> print(json.dumps(markers.default_environment(), indent=4))
    {
        "implementation_name": "cpython",
        "implementation_version": "3.13.3",
        "os_name": "posix",
        "platform_machine": "x86_64",
        "platform_release": "6.14.0-37-generic",
        "platform_system": "Linux",
        "platform_version": "#37-Ubuntu SMP PREEMPT_DYNAMIC Fri Nov 14 22:10:32 UTC 2025",
        "python_full_version": "3.13.3",
        "platform_python_implementation": "CPython",
        "python_version": "3.13",
        "sys_platform": "linux"
    }
