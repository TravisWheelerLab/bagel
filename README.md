# BAGEL

**B**enchmarking the **A**nnotation of **G**enomic **EL**ements

BAGEL runs sequence-search tools against a benchmark whose answers are known.
For each tool it reports how many of the planted sequences the tool found, how
many false positives it reported, and how much time and memory it used. BAGEL
is a Nextflow workflow, a scorer, and one small wrapper directory per tool. It
was started at the PSSS codeathon in September 2021.

## Requirements

- Nextflow and Java 17 or later. The workflow is DSL2 and has been run with
  Nextflow 25.10.4.
- Python 3 for the scorer, which uses only the standard library. It has been
  run with Python 3.12.
- Every tool you ask for, on your `PATH`. The wrappers have been run with
  HMMER 3.4 and its Easel miniapps, BATH 2.0.0-rc9, BLAST+ 2.17.0, MMseqs2,
  DIAMOND 2.2.9, LAST 1655 and pyrodigal 3.7.1.
- `uv`, only for the tests and the plotting script.

## Running the workflow

The repository includes a 360 kB benchmark for testing. This command runs two
tools on it and needs HMMER and the Easel miniapps:

    nextflow run main.nf --benchmark tests/fixtures/micro/micro \
        --tools nhmmer,hmmsearch-orfs --cpus 4 --outdir results

| Option | Meaning | Default |
|---|---|---|
| `--benchmark` | path prefix shared by the benchmark files | required |
| `--tools` | comma-separated names of directories under `tools/` | required |
| `--cpus` | threads given to each prepare and search stage | 16 |
| `--emax` | E-value limit passed to every tool | 100 |
| `--outdir` | directory for the results | `results` |

The workflow runs one prepare or search stage at a time, so two timed stages
never compete for cores.

## Benchmark files

A benchmark is five files that share a path prefix. `transmark-create` in
[TravisWheelerLab/BATH-paper](https://github.com/TravisWheelerLab/BATH-paper)
writes them. Each protein family is split into a training set and a test set.
`transmark-create` plants the test sequences as DNA in simulated background
sequence and adds decoy open reading frames made from shuffled proteins.

| File | Contents |
|---|---|
| `<prefix>.AA.msa` | Stockholm file with one protein alignment per query family, named `TRAIN.<family>` |
| `<prefix>.DNA.msa` | the same alignments as DNA |
| `<prefix>.fa` | the target DNA |
| `<prefix>.pos` | one line per planted sequence: `<family>/<n> <target> <source> <start> <end>`. Coordinates are 1-based, and a start greater than the end means the reverse strand. |
| `<prefix>.tbl` | one line per query family |

`bin/bagel-cut-benchmark` cuts the targets of a benchmark into pieces of one
length, to test tools on truncated domains. `docs/benchmarks.rst` describes
its output.

## Output

`results.tsv` has one row per tool. Its columns are:

- `n_queries`, `n_positives`: the number of query families and of planted
  sequences.
- `n_hits_kept`, `n_tp`, `n_fp`, `n_ignored`: hits left after overlapping hits
  are removed, and how many of them the scorer called true positive, false
  positive or neither.
- `sens_at_<x>_fp_per_query` for x = 0.01, 0.1, 1 and 10: the fraction of
  planted sequences found by the time the tool, read from its best hit
  downward, has reported x false positives per query family.
- `mer`, `mer_fn`, `mer_fp`, `mer_evalue`: the smallest value of false
  positives plus missed sequences over all E-value thresholds, its two parts,
  and the threshold that gives it.
- `mean_frac_found_before_first_fp_per_family`: for each family, the fraction
  of its planted sequences found before its first false positive, averaged
  over families.
- `version`, and for the prepare and search stages: `_wall_s`, `_cpu_s`,
  `_peak_mem_gb` and `_peak_single_process_gb`. `bin/bagel-time` measures
  them. It adds up the memory of every process in the stage once a second,
  counting memory shared between processes once, and `_peak_mem_gb` is the
  largest total it saw. Some wrappers run several search jobs side by side,
  and for those the total is larger than the largest single process.

The output directory also holds:

- `curves.tsv`: for each tool, one row per false positive, with the fraction
  of planted sequences found up to that point, and a last row for the end of
  the tool's hit list.
- `hits/<tool>.hits.tsv`: the hits each wrapper reported.
- `scores/<tool>.annotated.tsv`: every kept hit with the scorer's call.
- `trace.tsv`: the Nextflow trace.

To draw the curves:

    uv run --script bin/bagel-plot --curves results/curves.tsv --out results/curves

## Scoring rules

`bin/bagel-score` applies these rules, which follow the transmark scripts in
BATH-paper:

1. Sort a tool's hits by E-value. On a tie, the hit with the higher bit score
   comes first.
2. Drop a hit if it overlaps a better hit for the same family, on the same
   target and strand, by more than half the length of the shorter of the two.
3. A hit matches a planted sequence if the two overlap by more than half the
   length of the shorter of the two. If it matches several, the one with the
   largest overlap is used.
4. A hit is a true positive if the planted sequence it matches belongs to its
   own family and lies on the same strand. Only the best hit to each planted
   sequence counts.
5. A hit is a false positive if it matches no planted sequence. Hits to decoys
   and to background sequence are false positives.
6. Other hits are ignored: hits that match a planted sequence of another
   family or one on the opposite strand, and further hits to a planted
   sequence that is already found.

## Adding a tool

Create `tools/<name>/` with four executable files:

| File | Arguments | Purpose |
|---|---|---|
| `version` | none | print one line that identifies the tool version |
| `prepare` | `<queries_aa.sto> <queries_dna.sto> <targets.fa> <outdir> <cpus>` | build what the search needs, such as profiles, an index or translated ORFs |
| `search` | `<prepared_dir> <targets.fa> <outdir> <cpus> <emax>` | run the search |
| `normalize` | `<search_dir>` | print one hit per line |

`normalize` prints six tab-separated columns: E-value, bit score, start, end,
target name and query family. Start and end are 1-based DNA coordinates in the
target, with start greater than end for a hit on the reverse strand. The family
is the name without the `TRAIN.` prefix. The workflow times `prepare` and
`search` and does not time `normalize`.

A tool that takes single sequences as queries, not profiles, gets every
training sequence of every family as a query, and `normalize` reports the
family each sequence came from. These queries are named `TRAIN.<family>.<n>`,
and `normalize` drops the `TRAIN.` prefix and the trailing `.<n>`. For such a
tool, treat `emax` as the expected number of chance alignments for one query
sequence against all the target DNA. Some tools compute E-values over a different search space. See the `last` and
`diamond-blastx` wrappers for the conversion.

## Included wrappers

| Name | What it runs |
|---|---|
| `bath` | BATH: protein profile HMMs against DNA |
| `bath-fs` | BATH with frameshift-aware alignment (`--fs`) |
| `bath-fpw` | BATH with one single-sequence profile per training sequence, built with `bathbuild` from the unaligned sequences |
| `hmmsearch-orfs` | hmmsearch with protein profile HMMs against the six-frame ORFs that `esl-translate` finds in the targets |
| `hmmsearch-orfs-fpw` | phmmer with every training sequence as a query against the same six-frame ORFs |
| `hmmsearch-pyrodigal` | hmmsearch against the genes that pyrodigal predicts in the targets, in metagenomic mode |
| `nhmmer` | nhmmer with DNA profile HMMs, as a DNA-to-DNA baseline |
| `mmseqs-profile` | MMseqs2 with one protein profile per family against the DNA targets |
| `mmseqs-fpw` | MMseqs2 with the training sequences in a plain protein database, searched by the DNA targets |
| `tblastn` | tblastn with every training sequence as a query |
| `diamond-blastx` | DIAMOND blastx of the DNA targets, in overlapping 100-kb windows, against the training sequences |
| `last` | LAST of the DNA targets against the training sequences |

## Tests

    uv run --no-project --with pytest pytest tests

The tests cover the scorer, the timing and cutting scripts, each wrapper's
`normalize`, and one run of the workflow on the micro benchmark. The workflow test is skipped when Nextflow or
HMMER is not installed.

## History

The Python runner and the DSL1 workflow from the codeathon version were
removed in December 2026. They remain in the git history; `0e59e77` is the
last commit before the rewrite began.
