Workflow
========

``main.nf`` is a Nextflow DSL2 workflow. It takes a benchmark and a list of
tools. ``PREPARE``, ``SEARCH``, ``NORMALIZE`` and ``SCORE`` run once for each
tool. ``REPORT`` runs once for the whole run.

Processes
---------

``PREPARE``
    Consumes the tool's directory, the two ``.msa`` files and the target
    FASTA. It creates a ``prepared`` directory, runs ``tools/<name>/version``
    and saves its output, and runs ``tools/<name>/prepare`` under the timer.
    It emits the ``prepared`` directory and the version and timing files.

``SEARCH``
    Consumes the tool's directory, the ``prepared`` directory and the target
    FASTA. It runs ``tools/<name>/search`` under the timer, with ``--emax``
    as the last argument. It emits a ``searched`` directory and the timing
    file.

``NORMALIZE``
    Runs ``tools/<name>/normalize`` on the ``searched`` directory and
    writes the six-column hit table ``<tool>.hits.tsv``. It is not timed.

``SCORE``
    Runs ``bagel-score`` on the hit table with the benchmark's ``.pos`` and
    ``.tbl`` files. It emits ``<tool>.summary.tsv``, ``<tool>.curve.tsv`` and
    ``<tool>.annotated.tsv``. See :doc:`scoring`.

``REPORT``
    Runs once, after every tool has finished. It consumes every summary and
    curve file, version file and timing file, and runs ``bagel-report``. It
    writes ``results.tsv`` and ``curves.tsv``. ``bagel-report`` writes one
    row per tool and joins the curves of all tools into one file. The
    annotated files do not go to ``REPORT``.

Timing
------

``bin/bagel-time`` times each prepare and search stage. It records three
values: wall time, CPU time, and peak memory. Peak memory is the total, over
all processes that the stage has running at that moment, so a wrapper that
starts several search jobs side by side is counted for all of them together.
``bagel-time`` samples the processes at a fixed interval and adds up their
proportional set size, so pages shared between processes count once.
``bagel-report`` writes the values to ``results.tsv`` as
``prepare_wall_s``, ``prepare_cpu_s``, ``search_wall_s`` and ``search_cpu_s``
for time, and as ``<stage>_peak_mem_gb`` for the peak total memory, where
``<stage>`` is ``prepare`` or ``search``. A second column,
``<stage>_peak_single_process_gb``, gives the peak memory of the largest single
process.

Timing covers only the ``prepare`` and ``search`` scripts. Starting Nextflow,
staging files, and the normalize, score and report steps are outside it.

CPU budget
----------

``nextflow.config`` gives each ``PREPARE`` and ``SEARCH`` task ``--cpus``
cores, and sets the budget of the local executor to ``--cpus + 2``. Two such
tasks together need ``2 * cpus`` cores, which is more than the budget when
``--cpus`` is greater than 2. The workflow therefore runs one prepare or search
stage at a time, and timed stages do not compete for cores. The normalize,
score and report tasks use the default of one core each, so up to two of them
can run beside a timed stage. With ``--cpus`` of 2 or less, two timed stages
fit in the budget and can overlap.

Output directory
----------------

``--outdir`` (default ``results``) holds:

``results.tsv``
    one row per tool: scores, version, and the time and memory columns
``curves.tsv``
    the curves of all tools, for plotting
``hits/<tool>.hits.tsv``
    the hits the wrapper reported, in the six-column format
``scores/<tool>.summary.tsv``, ``scores/<tool>.curve.tsv``
    the scorer's output for one tool
``scores/<tool>.annotated.tsv``
    every kept hit with the scorer's call
``trace.tsv``
    the Nextflow trace, with the fields ``process``, ``tag``, ``status``,
    ``exit``, ``realtime``, ``%cpu``, ``peak_rss``, ``peak_vmem``, ``rchar``
    and ``wchar``

Plotting
--------

``bin/bagel-plot`` draws false positives per query (log scale on the x axis)
against the fraction of positives found. It declares its dependency,
matplotlib, in the script header, so ``uv run --script`` installs it::

    uv run --script bin/bagel-plot --curves results/curves.tsv --out results/curves

This writes ``results/curves.pdf`` and ``results/curves.png``. Other options:

.. list-table::
   :header-rows: 1
   :widths: 20 55 15

   * - Option
     - Meaning
     - Default
   * - ``--curves``
     - one or more curve files (required)
     -
   * - ``--out``
     - output prefix (required)
     -
   * - ``--xmin``, ``--xmax``
     - limits of the x axis
     - 0.001, 10
   * - ``--labels``
     - TSV file of tool name and display label, in legend order
     -
   * - ``--title``
     - plot title
     -
   * - ``--width-in``, ``--height-in``
     - figure size in inches
     - 5.0, 3.6

The script gives each of the nine bundled tools a fixed colour and line style,
so a tool looks the same whichever tools share the plot.
