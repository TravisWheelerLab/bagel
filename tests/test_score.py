"""Tests for bin/bagel-score against the transmark-tiny fixture and small cases."""

import importlib.machinery
import importlib.util
import math
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "transmark-tiny"

loader = importlib.machinery.SourceFileLoader("bagel_score", str(ROOT / "bin" / "bagel-score"))
spec = importlib.util.spec_from_loader("bagel_score", loader)
bs = importlib.util.module_from_spec(spec)
loader.exec_module(bs)


def run_fixture():
    return bs.score(str(FIXTURE / "tiny.pos"), str(FIXTURE / "tiny.tbl"),
                    str(FIXTURE / "nhmmer.hits.tsv"))


@pytest.fixture(scope="module")
def tiny():
    return run_fixture()


def run_small(tmp_path, pos_lines, hit_lines, nq=1):
    """Score hand-built data. Each hit is (evalue, bits, from, to, target, family)."""
    pos = tmp_path / "t.pos"
    pos.write_text("".join(l + "\n" for l in pos_lines))
    tbl = tmp_path / "t.tbl"
    tbl.write_text("".join("fam%d\n" % i for i in range(nq)))
    hits = tmp_path / "t.hits"
    hits.write_text("".join("\t".join(str(v) for v in h) + "\n" for h in hit_lines))
    return bs.score(str(pos), str(tbl), str(hits))


def classes(result):
    return [h.cls for h in result["kept"]]


# Fixture tests

def test_annotation_matches_reference(tiny):
    ref = {}
    for line in (FIXTURE / "nhmmer.reference.annotated").read_text().splitlines():
        f = line.split()
        matched = "-" if f[6].startswith("decoy/") else f[6]
        relation = "-" if f[7] == "decoy" else f[7]
        ref[(f[5], f[4], int(f[2]), int(f[3]))] = (matched, relation)
    mine = {(h.family, h.target, int(h.fields[2]), int(h.fields[3])): (h.matched, h.relation)
            for h in tiny["kept"]}
    assert set(mine) == set(ref)
    for key, value in ref.items():
        assert mine[key] == value, key


def reference_summary():
    for line in (FIXTURE / "nhmmer.reference.mer").read_text().splitlines():
        if "*summary*" in line:
            f = line.split()
            return int(f[1]), int(f[2]), int(f[3]), int(f[4])
    raise AssertionError("no summary line")


def test_mer_matches_reference(tiny):
    mer, npos, fn, fp = reference_summary()
    got = bs.minimum_error_rate(tiny["kept"], len(tiny["positives"]))
    assert len(tiny["positives"]) == npos
    assert got[:3] == (mer, fn, fp)


def rocplot_grid(n_queries):
    """Yield (x, y) from the no-bootstrap rocplot output; x recomputed from its grid."""
    base = math.floor(math.log10(1.0 / n_queries) * 10)
    lines = [l for l in (FIXTURE / "nhmmer.reference.nobootstrap.xy").read_text().splitlines()
             if l.strip() and l.strip() != "&"]
    assert lines
    for i, line in enumerate(lines):
        x_ref, y_ref = (float(v) for v in line.split())
        x = 10 ** ((base + i) / 10)
        assert x == pytest.approx(x_ref, abs=1e-5)
        yield x, y_ref


def test_curve_matches_rocplot_in_reference_order():
    """Rank the hits in file order, which is the reference order (sort -g).

    The tolerance is 1e-5 because rocplot prints 5 decimals.
    """
    positives = bs.read_positives(str(FIXTURE / "tiny.pos"))
    nq = bs.count_queries(str(FIXTURE / "tiny.tbl"))
    kept = bs.remove_redundant(bs.read_hits(str(FIXTURE / "nhmmer.hits.tsv")))
    bs.classify(kept, positives)
    curve = bs.build_curve(kept, len(positives))
    for x, y_ref in rocplot_grid(nq):
        assert bs.sensitivity_at(curve, x, nq) == pytest.approx(y_ref, abs=1e-5), x


def test_curve_matches_rocplot_with_bitscore_tie_break(tiny):
    """Compare with this scorer's own E-value tie order (bitscore descending).

    The reference breaks E-value ties by the text of the whole line, so a
    grid point can move by one positive when a TP and a FP share an E-value.
    The tolerance is therefore one positive plus print rounding, and only a
    few grid points may differ at all.
    """
    nq = tiny["n_queries"]
    tol = 1.0 / len(tiny["positives"]) + 1e-5
    differing = 0
    for x, y_ref in rocplot_grid(nq):
        got = bs.sensitivity_at(tiny["curve"], x, nq)
        assert got == pytest.approx(y_ref, abs=tol), x
        differing += abs(got - y_ref) > 1e-5
    assert differing <= 3


def test_cli_writes_outputs(tmp_path, capsys):
    prefix = str(tmp_path / "p")
    bs.main(["--pos", str(FIXTURE / "tiny.pos"), "--tbl", str(FIXTURE / "tiny.tbl"),
             "--hits", str(FIXTURE / "nhmmer.hits.tsv"), "--tool", "nhmmer",
             "--out-prefix", prefix, "--fp-per-query", "0.1,1"])
    header, data = (tmp_path / "p.summary.tsv").read_text().splitlines()
    cols = dict(zip(header.split("\t"), data.split("\t")))
    assert cols["mer"] == "77" and cols["mer_fn"] == "69" and cols["mer_fp"] == "8"
    assert "sens_at_0.1_fp_per_query" in cols and "sens_at_10_fp_per_query" not in cols
    curve = (tmp_path / "p.curve.tsv").read_text().splitlines()
    assert curve[0] == "tool\tfp_per_query\tn_fp\tn_tp\tfrac_found"
    assert len(curve) == 1 + int(cols["n_fp"]) + 1
    first = (tmp_path / "p.annotated.tsv").read_text().splitlines()[0].split("\t")
    assert len(first) == 9 and first[-1] in ("TP", "FP", "IGNORE")


# Hand-built cases

POS = ["famA/1 t1 src 100 200", "famB/1 t1 src 500 600"]


def test_opposite_strand_is_ignored(tmp_path):
    r = run_small(tmp_path, POS, [(1e-10, 50, 200, 100, "t1", "famA")])
    assert classes(r) == ["IGNORE"]
    assert r["kept"][0].relation == "opposite"


def test_other_family_positive_is_ignored(tmp_path):
    r = run_small(tmp_path, POS, [(1e-10, 50, 500, 600, "t1", "famA")])
    assert classes(r) == ["IGNORE"]
    assert r["kept"][0].matched == "famB/1"


def test_duplicate_hit_counts_once(tmp_path):
    # Two non-overlapping hits (so neither is removed as redundant) both
    # match the same positive; only the better one is a TP.
    r = run_small(tmp_path, ["famA/1 t1 src 100 300"],
                  [(1e-10, 50, 100, 190, "t1", "famA"),
                   (1e-5, 40, 210, 300, "t1", "famA")])
    assert classes(r) == ["TP", "IGNORE"]
    assert r["curve"][-1][1] == 1


def test_no_overlap_is_fp(tmp_path):
    r = run_small(tmp_path, POS, [(1e-3, 20, 1000, 1100, "t1", "famA"),
                                  (1e-3, 20, 100, 200, "other", "famA")])
    assert classes(r) == ["FP", "FP"]
    assert r["curve"][-1][:2] == (2, 0)


def test_overlap_at_threshold_is_not_a_match(tmp_path):
    # Hit 100..199 overlaps positive 100..300 by 100 of 100 (shorter): match.
    # Hit 250..349 overlaps 51 of 100: match. Hit 300..399 overlaps 1 of 100.
    r = run_small(tmp_path, ["famA/1 t1 src 100 300"],
                  [(1e-9, 50, 300, 399, "t1", "famA")])
    assert classes(r) == ["FP"]


def test_redundancy_removal(tmp_path):
    hits = [(1e-10, 50, 100, 200, "t1", "famA"),
            (1e-5, 40, 110, 210, "t1", "famA"),     # same group, overlaps: dropped
            (1e-5, 40, 110, 210, "t1", "famC"),     # other family: kept
            (1e-5, 40, 210, 110, "t1", "famA"),     # other strand: kept
            (1e-5, 40, 190, 400, "t1", "famA")]     # overlaps 11 of 101 shorter: kept
    r = run_small(tmp_path, POS, hits)
    assert len(r["kept"]) == 4
    assert (r["kept"][0].lo, r["kept"][0].evalue) == (100, 1e-10)


def test_sort_order_breaks_ties_by_bitscore(tmp_path):
    hits = [(1e-5, 10, 1000, 1100, "t2", "famA"),
            (1e-5, 90, 2000, 2100, "t2", "famA")]
    r = run_small(tmp_path, POS, hits)
    assert [h.bitscore for h in r["kept"]] == [90, 10]


def test_sensitivity_and_mer_small(tmp_path):
    hits = [(1e-10, 50, 100, 200, "t1", "famA"),
            (1e-9, 40, 1000, 1100, "t2", "famA"),
            (1e-8, 40, 500, 600, "t1", "famB")]
    r = run_small(tmp_path, POS, hits, nq=2)
    assert classes(r) == ["TP", "FP", "TP"]
    assert bs.sensitivity_at(r["curve"], 0.25, 2) == 0.5   # before the first FP
    assert bs.sensitivity_at(r["curve"], 0.5, 2) == 1.0    # last point at or below 0.5 is after the later TP
    assert bs.sensitivity_at(r["curve"], 10, 2) == 1.0     # fewer FPs than allowed
    assert bs.minimum_error_rate(r["kept"], 2)[:3] == (1, 1, 0)


def brute_force_remove_redundant(sorted_hits):
    """The rule as first written: compare each hit with every kept hit."""
    kept = []
    for hit in sorted_hits:
        if any(k.family == hit.family and k.target == hit.target and k.strand == hit.strand
               and bs.overlap_fraction(hit.lo, hit.hi, k.lo, k.hi) > bs.OVERLAP_THRESHOLD
               for k in kept):
            continue
        kept.append(hit)
    return kept


def brute_force_match(hit, positives):
    """The rule as first written: compare the hit with every positive."""
    best, best_frac = None, 0.0
    for pos in positives:
        if pos.target != hit.target:
            continue
        frac = bs.overlap_fraction(hit.lo, hit.hi, pos.lo, pos.hi)
        if frac > bs.OVERLAP_THRESHOLD and frac >= best_frac:
            best, best_frac = pos, frac
    return "-" if best is None else best.name


def test_sorted_lookups_match_brute_force():
    """Random crowded hits and overlapping positives of mixed lengths."""
    import random
    rng = random.Random(7)
    positives = []
    for i in range(60):
        lo = rng.randrange(1, 3000)
        hi = lo + rng.choice([20, 90, 400, 1500])
        start, end = (lo, hi) if rng.random() < 0.5 else (hi, lo)
        positives.append(bs.Positive("fam%d/%d" % (i % 3, i), "t%d" % (i % 2), start, end))
    hits = []
    for i in range(1500):
        lo = rng.randrange(1, 4500)
        hi = lo + rng.choice([5, 30, 120, 600, 2500])
        start, end = (lo, hi) if rng.random() < 0.5 else (hi, lo)
        hits.append(bs.Hit([str(rng.choice([1e-9, 1e-3, 0.5, 3.0])), str(rng.randrange(10, 99)),
                            str(start), str(end), "t%d" % rng.randrange(2),
                            "fam%d" % rng.randrange(3)]))
    hits.sort(key=bs.Hit.sort_key)
    kept = bs.remove_redundant(hits)
    assert kept == brute_force_remove_redundant(hits)
    assert 100 < len(kept) < len(hits)
    bs.classify(kept, positives)
    assert [h.matched for h in kept] == [brute_force_match(h, positives) for h in kept]
    assert {"TP", "FP", "IGNORE"} == {h.cls for h in kept}
