Tools
=====

A tool is a directory ``tools/<name>/`` with four executable files. The
workflow runs each one as a command. The bundled wrappers are bash scripts.

Wrapper contract
----------------

.. list-table::
   :header-rows: 1
   :widths: 12 38 40

   * - File
     - Arguments
     - Purpose
   * - ``version``
     - none
     - prints one line that identifies the tool version
   * - ``prepare``
     - ``<queries_aa.sto> <queries_dna.sto> <targets.fa> <outdir> <cpus>``
     - builds what the search needs, such as profiles, an index or translated
       open reading frames, and writes it to ``<outdir>``
   * - ``search``
     - ``<prepared_dir> <targets.fa> <outdir> <cpus> <emax>``
     - runs the search and writes its raw output to ``<outdir>``
   * - ``normalize``
     - ``<search_dir>``
     - prints one hit per line on standard output

``prepare`` and ``search`` receive their directories already created. The
``prepared_dir`` argument of ``search`` is the ``outdir`` that ``prepare``
wrote to. ``normalize`` reads the ``outdir`` that ``search`` wrote to.

``normalize`` prints six tab-separated columns: E-value, bit score, start,
end, target name and query family. Start and end are 1-based DNA coordinates
in the target, with start greater than end for a hit on the reverse strand.
A tool that does not report a bit score can print any number that is useful
for breaking E-value ties. The ``last`` wrapper prints the alignment score.

The workflow times ``prepare`` and ``search`` and does not time ``normalize``.

Query names and families
------------------------

Every query in a benchmark belongs to a family. The alignments in the
``.msa`` files are named ``TRAIN.<family>``, and their sequences are named
``TRAIN.<family>.<n>``. ``normalize`` has to print the family name without the
``TRAIN.`` prefix, because the scorer compares it with the family names in the
``.pos`` file.

* A profile tool builds one profile per alignment. The profile keeps the
  name ``TRAIN.<family>``, and ``normalize`` removes the prefix.
* A tool that takes single sequences as queries gets every training sequence of
  every family. The hit names a sequence ``TRAIN.<family>.<n>``, and
  ``normalize`` removes the prefix and the trailing ``.<n>``.

.. _emax:

The emax argument
-----------------

``--emax`` is the E-value limit that the workflow passes to ``search``. The
scorer sorts hits by E-value, so a larger limit adds hits at the low-scoring
end of the curves.

For a profile tool, ``emax`` is the usual E-value cutoff of one profile query
against all the target DNA. The wrappers pass it straight to the tool (``-E``
for the HMMER-style tools and BATH, ``-e`` for MMseqs2). The two hmmsearch
wrappers also set ``--domE`` to the same value, because their ``normalize``
reports one hit per domain and uses the domain E-value.

For a tool that takes single sequences as queries, ``emax`` means the expected
number of chance alignments for one query sequence against all the target DNA.
``tblastn`` computes its E-value that way, so ``tblastn`` takes ``emax``
unchanged. The ``diamond-blastx`` and ``last`` wrappers convert, because those
tools compute E-values over a different search space. The comments in the two
``search`` scripts give the conversion. With P proteins, T target sequences
and a total target length of L letters:

* DIAMOND blastx computes an E-value for one query against the whole protein
  database. The wrapper's queries are 10-kb windows of the targets (see
  below), so it passes ``-e`` as ``emax * P / W``, where W is the number of
  windows.
* ``lastal -D`` takes the number of query letters per expected chance
  alignment against the whole database. The wrapper passes ``L / (emax * P)``,
  with a minimum of 1.

Bundled wrappers
----------------

The queries column gives what each tool searches with: one profile per
family, or every training sequence. In the commands, ``$cpus`` and ``$emax``
are the arguments the workflow passes.

.. list-table::
   :header-rows: 1
   :widths: 14 12 74

   * - Name
     - Queries
     - What it runs
   * - ``bath``
     - profile
     - ``bathbuild --cpu $cpus`` on the protein alignments, then
       ``bathsearch --cpu $cpus -E $emax`` of the profiles against the DNA
       targets. This is the BATH default mode: translated alignment without
       frameshifts.
   * - ``bath-fs``
     - profile
     - the same, with ``bathbuild --fs`` and ``bathsearch --fs``. The build
       adds the frameshift statistics that ``bathsearch --fs`` needs.
   * - ``bath-fpw``
     - sequences
     - ``bathbuild --cpu $cpus`` builds one profile per training sequence from
       the unaligned sequences, with the single-sequence defaults. ``bathsearch
       --cpu $cpus -E $emax`` searches the DNA targets in the default mode,
       as for ``bath``.
   * - ``hmmsearch-orfs``
     - profile
     - ``hmmbuild`` on the protein alignments. ``esl-translate`` (default
       settings, so ORFs of at least 20 amino acids) translates the targets
       in six frames. ``hmmsearch -E $emax --domE $emax`` searches the ORFs.
       ``normalize`` converts amino acid positions in the ORF back to DNA
       coordinates.
   * - ``hmmsearch-orfs-fpw``
     - sequences
     - ``esl-translate`` (default settings) translates the targets in six
       frames. ``phmmer -E $emax --domE $emax`` searches the ORFs with every
       training sequence as a query. ``normalize`` converts amino acid
       positions in the ORF back to DNA coordinates, as for
       ``hmmsearch-orfs``.
   * - ``hmmsearch-pyrodigal``
     - profile
     - the same, but the proteins come from ``pyrodigal -p meta``, which
       predicts genes in metagenomic mode. The version line also reports the
       pyrodigal version.
   * - ``nhmmer``
     - profile
     - ``hmmbuild`` on the DNA alignments, then ``nhmmer -E $emax``. This is
       a DNA-to-DNA baseline and does not use the protein alignments.
   * - ``mmseqs-profile``
     - profile
     - ``mmseqs createdb`` on the targets, ``mmseqs convertmsa`` and ``mmseqs
       msa2profile --match-mode 1`` on the protein alignments, then ``mmseqs
       search -e $emax`` with the DNA targets as the query database, so
       MMseqs2 translates the DNA. The flags follow ``x-mmseqs`` in
       BATH-paper.
   * - ``mmseqs-fpw``
     - sequences
     - ``mmseqs createdb`` on the targets and on the training sequences, then
       ``mmseqs search -e $emax`` with the DNA targets as the query database
       and the training sequences as the target database, so MMseqs2
       translates the DNA.
   * - ``tblastn``
     - sequences
     - ``makeblastdb -dbtype nucl`` on the targets, then ``tblastn -evalue
       $emax`` with the training sequences as queries. The flags follow
       ``x-tblastn`` in BATH-paper.
   * - ``diamond-blastx``
     - sequences
     - ``diamond makedb`` on the training sequences, then ``diamond blastx -e
       <converted emax> --ultra-sensitive -k 0 --max-hsps 0`` with the
       DNA targets as queries, cut into overlapping 10-kb windows.
   * - ``last``
     - sequences
     - ``lastdb -q -c`` on the training sequences, then ``lastal -pBL62 -F0
       -m100 -K1 -fTAB`` with ``-D`` set from ``emax``.

Departures from default settings
--------------------------------

These are the choices that the script comments explain.

* Five wrappers split their queries into several files and run one search job
  per file at the same time, because one job with many threads uses the cores
  poorly. The two hmmsearch wrappers, ``hmmsearch-orfs-fpw`` and ``tblastn`` run ``cpus / 4`` jobs
  with 4 threads each, and ``nhmmer`` runs ``cpus / 8`` jobs with 8 threads
  each. With fewer cpus than one job's threads they run one job with ``cpus``
  threads. Every job searches the whole target set, so the E-values are the
  same as from one job. The memory columns in :doc:`workflow` count all the
  jobs together.
* ``last`` aligns without frameshifts (``-F0``) and uses the BLOSUM62 matrix
  (``-pBL62``). It does not train a codon substitution model: a model from
  ``last-train --codon`` includes frameshift rates, and on transmark00 the
  trained parameters found fewer positives than BLOSUM62 with ``-F15`` (61.9%
  against 66.0% at one false positive per query). ``-m100`` makes the search slower and
  more sensitive than the default ``-m10``. ``-K1`` drops an alignment whose
  DNA range lies inside a higher-scoring alignment. ``lastdb -q`` appends a
  stop symbol to each protein, and ``-c`` keeps soft-masked lowercase in the
  index.
* ``diamond-blastx`` uses ``--ultra-sensitive -k 0``, as ``x-diamond`` does in
  BATH-paper, and adds ``--max-hsps 0``. Without that flag DIAMOND reports one
  alignment per pair of target sequence and protein, and a target sequence
  here holds many planted copies of a family. ``x-diamond`` also passes
  ``-F 15`` to align across frameshifts, and this wrapper does not.
* ``diamond-blastx`` cuts each target into windows of 10,000 nucleotides that
  overlap by 5,000, and gives DIAMOND one window per query. DIAMOND misses
  alignments when a query is long. On transmark00, which has ten 100-Mb
  targets, it found 67.6% of the planted sequences at 1 false positive per
  query when it was given the targets in 100-kb windows, and 71.5% in 10-kb
  windows. With ``-F 15`` it found 58.9% on the whole targets and 71.3% in
  100-kb windows. We have not tried windows shorter than 10 kb. ``normalize`` converts
  window coordinates back to target coordinates. A hit that lies in the
  overlap of two windows is reported twice, and the scorer drops the copy as
  redundant. The overlap must be longer than the longest planted sequence.
* ``hmmsearch-orfs``, ``hmmsearch-orfs-fpw`` and ``hmmsearch-pyrodigal``
  report one hit per domain,
  with the domain's independent E-value and score, not one per sequence.
