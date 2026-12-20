Adding a tool
=============

This example adds a wrapper for ``foosearch``, a made-up program. ``foobuild``
makes one profile file from the protein alignments. ``foosearch`` searches a
DNA FASTA file with it and writes a tab-separated table with the columns
target, profile, start, end, E-value and score.

1. Create the directory and four executable files::

       mkdir tools/foosearch
       touch tools/foosearch/{version,prepare,search,normalize}
       chmod +x tools/foosearch/*

2. ``version`` prints one line::

       #!/usr/bin/env bash
       foosearch --version | head -1

3. ``prepare`` builds one profile per family from the protein alignments. It
   receives the five arguments in the order listed in :doc:`tools`::

       #!/usr/bin/env bash
       set -euo pipefail
       queries_aa=$1; queries_dna=$2; targets=$3; out=$4; cpus=$5
       foobuild --cpu "$cpus" "$out/queries.foo" "$queries_aa"

4. ``search`` writes into the output directory it is given and passes
   ``emax`` to the tool as an E-value limit::

       #!/usr/bin/env bash
       set -euo pipefail
       prepared=$1; targets=$2; out=$3; cpus=$4; emax=$5
       foosearch --cpu "$cpus" -E "$emax" "$prepared/queries.foo" "$targets" > "$out/hits.tsv"

5. ``normalize`` prints E-value, score, start, end, target and family. The
   profile names keep the ``TRAIN.`` prefix, which the script removes::

       #!/usr/bin/env bash
       set -euo pipefail
       searched=$1
       awk -v OFS='\t' '{ q = $2; sub(/^TRAIN\./, "", q); print $5, $6, $3, $4, $1, q }' "$searched/hits.tsv"

   If the tool reports a reverse-strand hit with start greater than end, the
   columns go through unchanged. If it reports a start and a length, or
   reports coordinates in amino acids, ``normalize`` has to convert them. The
   ``last`` and ``hmmsearch-orfs`` wrappers show two such conversions.

6. Run it on the micro benchmark::

       nextflow run main.nf --benchmark tests/fixtures/micro/micro \
           --tools foosearch --cpus 4 --outdir /tmp/foo-results

7. If the tool takes single sequences as queries, ``prepare`` converts the
   alignments with ``esl-reformat fasta`` (as ``tblastn`` does), and
   ``normalize`` also removes the trailing ``.<n>`` from the query name. Read
   :ref:`emax` to see what the E-value limit has to mean.

To add a test, ``tests/test_normalize.py`` holds the checks for each wrapper's
``normalize`` script.
