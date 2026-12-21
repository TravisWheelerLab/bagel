"""Tests for bin/bagel-cut-benchmark on the micro benchmark."""
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CUT = str(ROOT / "bin" / "bagel-cut-benchmark")
MICRO = ROOT / "tests" / "fixtures" / "micro" / "micro"
COMPLEMENT = str.maketrans("ACGTacgt", "TGCAtgca")


def read_fasta(path):
    seqs, name = {}, None
    for line in Path(path).read_text().splitlines():
        if line.startswith(">"):
            name = line[1:].split()[0]
            seqs[name] = []
        else:
            seqs[name].append(line)
    return {k: "".join(v) for k, v in seqs.items()}


def read_pos(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        name, target, source, start, end = line.split()
        rows.append((name, target, source, int(start), int(end)))
    return rows


def planted(seq, start, end):
    """The planted sequence as read on its own strand."""
    if start <= end:
        return seq[start - 1:end]
    return seq[end - 1:start].translate(COMPLEMENT)[::-1]


@pytest.fixture(scope="module", params=[150, 1200])
def cut(request, tmp_path_factory):
    out = tmp_path_factory.mktemp("cut") / "cut"
    subprocess.run([CUT, "--in-prefix", str(MICRO), "--out-prefix", str(out),
                    "--length", str(request.param)], check=True, capture_output=True)
    return request.param, out


def test_pieces_rebuild_the_targets(cut):
    length, out = cut
    original = read_fasta(str(MICRO) + ".fa")
    pieces = read_fasta(str(out) + ".fa")
    rebuilt = {}
    for name in sorted(pieces):
        target = name.rsplit("_p", 1)[0]
        rebuilt[target] = rebuilt.get(target, "") + pieces[name]
    assert rebuilt == original
    lengths = [len(s) for s in pieces.values()]
    assert max(lengths) == length
    assert sum(1 for n in lengths if n < length) <= len(original)


def test_fragments_carry_the_planted_nucleotides(cut):
    """Joining a positive's fragments in order gives the planted sequence."""
    length, out = cut
    original = read_fasta(str(MICRO) + ".fa")
    pieces = read_fasta(str(out) + ".fa")
    frags = {}
    header, *rows = Path(str(out) + ".frag.tsv").read_text().splitlines()
    assert header.split("\t")[0] == "fragment"
    for row in rows:
        frag, positive, piece, start, end, f_nt, p_nt, kept = row.split("\t")
        frags.setdefault(positive, []).append((int(frag.rsplit(".", 1)[1]), piece, int(start), int(end)))
        assert abs(int(end) - int(start)) + 1 == int(f_nt)
    positives = read_pos(str(MICRO) + ".pos")
    assert set(frags) == {p[0] for p in positives}
    for name, target, _source, start, end in positives:
        parts = [planted(pieces[piece], s, e) for _k, piece, s, e in sorted(frags[name])]
        if start > end:
            parts.reverse()
        assert "".join(parts) == planted(original[target], start, end)


def test_pos_lists_the_fragments_of_at_least_30_nt(cut):
    length, out = cut
    rows = Path(str(out) + ".frag.tsv").read_text().splitlines()[1:]
    kept = {r.split("\t")[0] for r in rows if r.split("\t")[7] == "yes"}
    assert all(int(r.split("\t")[5]) >= 30 for r in rows if r.split("\t")[7] == "yes")
    assert all(int(r.split("\t")[5]) < 30 for r in rows if r.split("\t")[7] == "no")
    pos = read_pos(str(out) + ".pos")
    assert {p[0] for p in pos} == kept
    assert len(pos) == len(kept)
    original = {p[0]: p for p in read_pos(str(MICRO) + ".pos")}
    for name, _piece, source, start, end in pos:
        parent = original[name.rsplit(".", 1)[0]]
        assert source == parent[2]
        assert (start > end) == (parent[3] > parent[4])
        assert 1 <= min(start, end) and max(start, end) <= length


def test_query_files_are_copied(cut):
    _length, out = cut
    for suffix in (".tbl", ".AA.msa", ".DNA.msa"):
        assert Path(str(out) + suffix).read_bytes() == Path(str(MICRO) + suffix).read_bytes()
