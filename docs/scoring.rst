Scoring
=======

``bin/bagel-score`` scores the hits of one tool. Its rules follow the
transmark scripts in BATH-paper.

Usage
-----

::

    bagel-score --pos P.pos --tbl P.tbl --hits H.tsv --tool NAME --out-prefix PREFIX

Two further options are not set by the workflow. ``--fp-per-query`` takes a
comma-separated list of false-positive rates for the ``sens_at`` columns
(default ``0.01,0.1,1,10``), and ``--max-evalue`` discards hits with a larger
E-value before scoring. The script writes ``PREFIX.annotated.tsv``,
``PREFIX.curve.tsv`` and ``PREFIX.summary.tsv``, and prints the summary values
on one line.

Input hits
----------

The hits file has six tab-separated columns: E-value, bit score, start, end,
target name and query family. Start and end are 1-based coordinates in the
target. A start greater than the end marks a hit on the reverse strand. A hit
with start equal to end is read as forward strand.

Scoring rules
-------------

1. The scorer sorts hits by E-value, lowest first. Ties go to the higher bit
   score, then to the target name, then to the start coordinate.
2. It removes redundant hits. Within one group of hits that share a query
   family, target and strand, a hit is dropped if it overlaps an
   already-kept, better hit by more than half the length of the shorter of
   the two.
3. For each kept hit, it finds the planted positive on the same target that
   overlaps the hit by more than half the length of the shorter of the two.
   The positive can belong to any family. If several positives qualify, the
   scorer takes the one with the largest overlap fraction, and the later one
   in the ``.pos`` file on a tie. It records whether the positive is on the
   same strand or the opposite strand.
4. It classifies each kept hit, in rank order:

   * True positive (TP): the matched positive belongs to the hit's query
     family, the strands are the same, and no better hit has already matched
     that positive.
   * False positive (FP): the hit matches no positive. Hits to decoys and to
     background sequence are false positives.
   * Ignored: every other kept hit. These are hits to a positive of another
     family, hits on the strand opposite a positive, and further hits to a
     positive that is already found.

Rule 3 picks one positive per hit before rule 4 compares families. A hit that
overlaps a positive of another family by more than it overlaps a positive of
its own family is therefore ignored, not counted as a true positive.

Metrics
-------

The summary file and ``results.tsv`` hold these columns.

.. list-table::
   :header-rows: 1
   :widths: 30 60

   * - Column
     - Definition
   * - ``tool``
     - the tool name
   * - ``n_queries``
     - the number of non-blank, non-comment lines in the ``.tbl`` file
   * - ``n_positives``
     - the number of lines in the ``.pos`` file
   * - ``n_hits_kept``
     - hits left after redundancy removal
   * - ``n_tp``, ``n_fp``, ``n_ignored``
     - how many kept hits are true positives, false positives, and ignored
   * - ``mer``, ``mer_fn``, ``mer_fp``, ``mer_evalue``
     - the minimum error rate. The scorer counts false positives plus missed
       positives (false negatives) after each kept hit that is a TP or an FP,
       and ``mer`` is the smallest total. It starts with no hits accepted,
       which gives a total of ``n_positives``. ``mer_fn`` and ``mer_fp`` are
       the two parts at the minimum. ``mer_evalue`` is the E-value of the hit
       where the minimum was reached, or ``-`` if no threshold does better
       than accepting nothing.
   * - ``sens_at_<x>_fp_per_query``
     - for x = 0.01, 0.1, 1 and 10: the fraction of positives found
       when the tool has reported x false positives per query. It is the
       ``frac_found`` of the last curve point whose ``fp_per_query``
       (``n_fp / n_queries``) is at most x. If the tool never exceeds x, it is
       the fraction found over all kept hits.
   * - ``mean_frac_found_before_first_fp_per_family``
     - for each family that has positives, the fraction of its positives
       found before the first false positive that the family's own hits
       produce, averaged over those families. A family with no hits
       contributes 0.

``results.tsv`` adds the columns ``version``, and the timing and memory
columns described in :doc:`workflow`.

Curve file
----------

``curves.tsv`` has one block of rows per tool, with these columns.

.. list-table::
   :header-rows: 1
   :widths: 20 60

   * - Column
     - Definition
   * - ``tool``
     - the tool name
   * - ``fp_per_query``
     - ``n_fp / n_queries``
   * - ``n_fp``
     - false positives up to and including this row
   * - ``n_tp``
     - true positives ranked before this false positive
   * - ``frac_found``
     - ``n_tp / n_positives``

There is one row per false positive. A final row repeats the last false
positive count with all true positives counted, so the curve ends at the
tool's full sensitivity. A tool with no false positives has only the final
row.

Annotated hits
--------------

``scores/<tool>.annotated.tsv`` has no header. Each line is a kept hit with
its six input columns, followed by the name of the matched positive (``-`` if
none), the strand relation (``same``, ``opposite`` or ``-``) and the class
(``TP``, ``FP`` or ``IGNORE``).
