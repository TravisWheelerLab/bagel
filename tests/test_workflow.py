"""End-to-end test: run main.nf on the micro benchmark with two tools."""
import csv
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MICRO = Path(__file__).resolve().parent / "fixtures" / "micro" / "micro"
TOOLS = ["nhmmer", "hmmsearch-orfs"]
COLUMNS = [
    "tool", "n_queries", "n_positives", "n_hits_kept", "n_tp", "n_fp",
    "n_ignored", "mer", "mer_fn", "mer_fp", "mer_evalue", "version",
    "prepare_wall_s", "prepare_cpu_s", "prepare_peak_mem_gb",
    "prepare_peak_single_process_gb", "search_wall_s", "search_cpu_s",
    "search_peak_mem_gb", "search_peak_single_process_gb",
]

# The micro benchmark has 5 families and 25 positives. A run with HMMER 3.4
# found 19 (nhmmer) and 21 (hmmsearch-orfs). The bounds leave room for small
# differences between HMMER versions.
MIN_TP = 10


@pytest.mark.skipif(
    any(shutil.which(p) is None for p in ("nextflow", "nhmmer", "esl-translate")),
    reason="nextflow, nhmmer and esl-translate must be on PATH",
)
def test_workflow_micro(tmp_path):
    outdir = tmp_path / "out"
    proc = subprocess.run(
        [
            "nextflow", "run", str(ROOT / "main.nf"),
            "--benchmark", str(MICRO),
            "--tools", ",".join(TOOLS),
            "--cpus", "2",
            "--outdir", str(outdir),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-3000:]

    with open(outdir / "results.tsv") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert sorted(r["tool"] for r in rows) == sorted(TOOLS)
    for r in rows:
        for col in COLUMNS:
            assert col in r, (r["tool"], col)
        assert int(r["n_queries"]) == 5
        assert int(r["n_positives"]) == 25
        assert MIN_TP <= int(r["n_tp"]) <= 25, r["tool"]
        assert int(r["n_hits_kept"]) >= int(r["n_tp"])

    for tool in TOOLS:
        assert (outdir / "hits" / f"{tool}.hits.tsv").stat().st_size > 0
        assert (outdir / "scores" / f"{tool}.summary.tsv").exists()
    assert (outdir / "curves.tsv").stat().st_size > 0
