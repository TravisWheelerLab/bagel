Overview
========

Requirements
------------

* Nextflow and Java 17 or later. The workflow is DSL2 and has been run with
  Nextflow 25.10.4.
* Python 3 for the scorer and the report script. They use only the standard
  library. They have been run with Python 3.12.
* ``uv``, only for the tests and for ``bin/bagel-plot``.
* Each tool you ask for, on your ``PATH``. The wrappers have been run with
  HMMER 3.4 and its Easel miniapps, BATH 2.0.0-rc9, BLAST+ 2.17.0, MMseqs2,
  DIAMOND 2.2.9, LAST 1655 and pyrodigal 3.7.1. Several wrappers call
  ``esl-reformat`` or ``esl-translate`` from Easel.

Quick start
-----------

The repository includes a 360 kB benchmark, ``tests/fixtures/micro``. This
command runs two tools on it and needs HMMER and the Easel miniapps::

    nextflow run main.nf --benchmark tests/fixtures/micro/micro \
        --tools nhmmer,hmmsearch-orfs --cpus 4 --outdir results

The scores are in ``results/results.tsv``. :doc:`workflow` lists the other
files in ``results/``.

Options
-------

.. list-table::
   :header-rows: 1
   :widths: 15 55 15

   * - Option
     - Meaning
     - Default
   * - ``--benchmark``
     - path prefix shared by the five benchmark files
     - required
   * - ``--tools``
     - comma-separated names of directories under ``tools/``
     - required
   * - ``--cpus``
     - threads given to each prepare and search stage
     - 16
   * - ``--emax``
     - E-value limit passed to every tool (see :ref:`emax`)
     - 100
   * - ``--outdir``
     - directory for the results
     - ``results``
   * - ``--tools_dir``
     - directory that holds the tool wrappers
     - ``tools/`` in the repository

Terms
-----

Benchmark
    Five files that share a path prefix: query alignments, target DNA, and the
    list of sequences planted in the target. See :doc:`benchmarks`.

Tool
    A search program, together with its wrapper directory under ``tools/``.
    The name of the directory is the name of the tool.

Wrapper
    The four executable files in a tool's directory. They build the tool's
    input, run it, and convert its output to a common hit format. See
    :doc:`tools`.

Stage
    One of the steps prepare, search, normalize, score and report. The
    workflow times prepare and search.

Tests
-----

::

    uv run --no-project --with pytest pytest tests

The tests cover the scorer, each wrapper's ``normalize`` script, and one run
of the workflow on the micro benchmark. The workflow test is skipped when
Nextflow or HMMER is not installed.
