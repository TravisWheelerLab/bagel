Benchmarks
==========

Benchmark files
---------------

A benchmark is five files that share a path prefix. ``--benchmark
tests/fixtures/micro/micro`` selects ``micro.AA.msa``, ``micro.DNA.msa``,
``micro.fa``, ``micro.pos`` and ``micro.tbl`` in that directory. The workflow
stops with an error if one of them is missing.

.. list-table::
   :header-rows: 1
   :widths: 20 60

   * - File
     - Contents
   * - ``<prefix>.AA.msa``
     - Stockholm file with one protein alignment per query family. Each
       alignment is named ``TRAIN.<family>`` in its ``#=GF ID`` line, and its
       sequences are named ``TRAIN.<family>.<n>``.
   * - ``<prefix>.DNA.msa``
     - the same alignments as DNA, in the same format
   * - ``<prefix>.fa``
     - the target DNA, in FASTA format
   * - ``<prefix>.pos``
     - one line per planted sequence: ``<family>/<n> <target> <source> <start>
       <end>``. The scorer does not use ``<source>``. Coordinates are 1-based, and a start greater than the end
       means the reverse strand.
   * - ``<prefix>.tbl``
     - one line per query family. The scorer counts the lines to get the
       number of queries.

Positives, decoys and background
--------------------------------

Each protein family is split into a training set and a test set. The
``TRAIN`` alignments are the queries. The test sequences are the positives:
they are planted as DNA in the target, at the places listed in the ``.pos``
file. The rest of the target is simulated background sequence. The generator
also adds decoy open reading frames made from shuffled proteins.

The scorer reads only the ``.pos`` and ``.tbl`` files, so it cannot tell
decoys from background. A hit that overlaps no positive is a
false positive, so hits to decoys and to background are scored the same way.
:doc:`scoring` gives the rules.

Generating a benchmark
----------------------

``transmark-create`` in https://github.com/TravisWheelerLab/BATH-paper writes
the five files, along with others the workflow does not read (``.loc``,
``.pfa`` and ``.ppos`` are the ones the micro benchmark leaves out). The file
``tests/fixtures/micro/README.md`` in the BAGEL repository gives the command
that made the micro benchmark: 5 families, 25 positives (10 on the reverse
strand), and one target sequence of 311850 bp. It lists the seed files and
inputs the command needs.

The last argument of ``transmark-create`` is the frameshift rate, the rate at
which it places insertions and deletions in the planted sequences. The
benchmarks used with BAGEL so far, including the micro benchmark, set it to
``0.0``, so their planted sequences have no frameshifts. A benchmark made with
a rate above zero tests whether a tool can align across frameshifts, which is
what the ``bath-fs`` wrapper and the ``-F15`` options of ``last`` and
``diamond-blastx`` are for.
