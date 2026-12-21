# micro benchmark

A small benchmark for the end-to-end test in `tests/test_workflow.py`. It has
5 query families (DUF2318, Fic, GldM_C, NQRA, YgbB), 25 planted positives (10
on the reverse strand), and one target sequence, `transmark1`, of 311850 bp.
The five files total about 360 kB.

Made with `transmark-create` from the BATH-paper repository, run in an empty
scratch directory with the same seed files and Pfam-derived inputs as the
`tiny` benchmark. The command, with paths shortened:

    transmark-create --pre --seed 1 -N 1 -L 300000 -R 10 -E 5 \
        --maxtrain 10 --maxtest 5 --maxfams 5 micro \
        data/seed-files/train-test.DNA.tfile data/seed-files/train-test.AA.tfile \
        ~/bin ~/src/hmmer-3.4/easel/miniapps \
        refs/BATH-paper/transmark/transmark3-bg.hmm 0.0

The last argument, `0.0`, is the frameshift rate, so the planted sequences
have no frameshifts. `-E` has to be at most `--maxtest`, so it is 5 here. Of the generator's
output files only `micro.AA.msa`, `micro.DNA.msa`, `micro.fa`, `micro.pos` and
`micro.tbl` are kept, because those are the files `main.nf` reads. `.loc`,
`.pfa` and `.ppos` were left out.

Consistency was checked once by script: every positive in `micro.pos` names
`transmark1` and lies inside the sequence, and the families in `micro.tbl`,
`micro.AA.msa` and `micro.DNA.msa` are the same five.
