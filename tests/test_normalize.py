"""Unit tests for tools/<name>/normalize.

Each fixture under tests/fixtures/normalize/<tool>/ holds a few lines of real
output from that tool, taken from a run on tests/fixtures/micro. The expected
rows were worked out by hand from the raw columns. For the tools that convert
protein coordinates to nucleotides (hmmsearch-orfs, hmmsearch-orfs-fpw, hmmsearch-pyrodigal, last)
a second test extracts the target DNA at the reported coordinates, translates
it with the standard genetic code, and compares the result to the protein
segment that the tool aligned.
"""
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
FIX = Path(__file__).resolve().parent / "fixtures"
MICRO_FA = FIX / "micro" / "micro.fa"

# tool -> expected rows: evalue, bits, from, to, target, query_family.
# A row with from > to is a reverse-strand hit.
EXPECTED = {
    # nhmmer --tblout: columns 7 and 8 are used as they are.
    "nhmmer": [
        ("4.4e-20", "68.8", 250386, 250675, "transmark1", "DUF2318"),
        ("5.5e-11", "38.9", 203266, 202993, "transmark1", "DUF2318"),
        ("5.6e-23", "77.5", 300242, 299871, "transmark1", "YgbB"),
        ("3.2e-13", "46.3", 203553, 203798, "transmark1", "DUF2318"),
    ],
    # bathsearch --tblout: columns 10 and 11 are used as they are.
    "bath": [
        ("8.6e-28", "93.1", 203270, 202974, "transmark1", "DUF2318"),
        ("1.3e-25", "86.1", 250384, 250683, "transmark1", "DUF2318"),
        ("5.4e-42", "139.7", 70839, 70381, "transmark1", "YgbB"),
        ("2e-21", "72.7", 203548, 203850, "transmark1", "DUF2318"),
    ],
    # Query names are TRAIN.<family>.<n>; both the prefix and the suffix go.
    # Families seen: DUF2318 (.7, .15), 1-cysPrx_C (.12), Fic.A (.4, the
    # family name itself holds a dot, so only the last .<n> is dropped).
    "bath-fpw": [
        ("8.6e-28", "93.1", 203270, 202974, "transmark1", "DUF2318"),
        ("1.3e-25", "86.1", 250384, 250683, "transmark1", "DUF2318"),
        ("5.4e-42", "139.7", 70839, 70381, "transmark1", "1-cysPrx_C"),
        ("2e-21", "72.7", 203548, 203850, "transmark1", "Fic.A"),
    ],
    "bath-fs": [
        ("8.6e-28", "93.1", 203270, 202974, "transmark1", "DUF2318"),
        ("1.3e-25", "86.1", 250384, 250683, "transmark1", "DUF2318"),
        ("5.4e-42", "139.7", 70839, 70381, "transmark1", "YgbB"),
        ("2e-21", "72.7", 203548, 203850, "transmark1", "DUF2318"),
    ],
    # hmmsearch on esl-translate ORFs. The ORF starts at coords=S..E. Forward
    # (S < E): from = S + 3*(ali_from - 1), to = S + 3*ali_to - 1.
    # Reverse (S > E): from = S - 3*(ali_from - 1), to = S - 3*ali_to + 1.
    # Row 1: S=203405, ali 46..144 -> 203405-135=203270, 203405-432+1=202974.
    # Row 2: S=250357, ali 10..109 -> 250357+27=250384, 250357+327-1=250683.
    # Row 3: S=279713, ali 5..86   -> 279713+12=279725, 279713+258-1=279970.
    # Row 4: S=125638, ali 64..151 -> 125638-189=125449, 125638-453+1=125186.
    "hmmsearch-orfs": [
        ("9.2e-27", "92.5", 203270, 202974, "transmark1", "DUF2318"),
        ("6.7e-25", "86.5", 250384, 250683, "transmark1", "DUF2318"),
        ("3.5e-27", "93.6", 279725, 279970, "transmark1", "Fic"),
        ("5.4e-08", "32.1", 125449, 125186, "transmark1", "DUF2318"),
    ],
    # phmmer on esl-translate ORFs, one query per training sequence. The
    # coordinates are worked out as for hmmsearch-orfs; only the query names
    # differ (TRAIN.DUF2318.7, TRAIN.DUF2318.15, TRAIN.Fic.A.4,
    # TRAIN.1-cysPrx_C.12).
    "hmmsearch-orfs-fpw": [
        ("9.2e-27", "92.5", 203270, 202974, "transmark1", "DUF2318"),
        ("6.7e-25", "86.5", 250384, 250683, "transmark1", "DUF2318"),
        ("3.5e-27", "93.6", 279725, 279970, "transmark1", "Fic.A"),
        ("5.4e-08", "32.1", 125449, 125186, "transmark1", "1-cysPrx_C"),
    ],
    # hmmsearch on pyrodigal genes. The description gives "# start # end #
    # strand". Strand 1: from = start + 3*(ali_from - 1),
    # to = start + 3*ali_to - 1. Strand -1: from = end - 3*(ali_from - 1),
    # to = end - 3*ali_to + 1.
    # Row 1: end=203336, ali 23..121 -> 203336-66=203270, 203336-363+1=202974.
    # Row 2: start=250441, ali 2..81 -> 250444, 250441+243-1=250683.
    # Row 3: end=196808, ali 10..177 -> 196781, 196808-531+1=196278.
    # Row 4: start=15322, ali 2..70  -> 15325, 15322+210-1=15531.
    "hmmsearch-pyrodigal": [
        ("9.1e-29", "93.2", 203270, 202974, "transmark1", "DUF2318"),
        ("4.3e-19", "62.1", 250444, 250683, "transmark1", "DUF2318"),
        ("4.5e-65", "212.0", 196781, 196278, "transmark1", "GldM_C"),
        ("6.3e-19", "61.4", 15325, 15531, "transmark1", "Fic"),
    ],
    # lastal -fTAB. Forward: from = start + 1, to = start + length.
    # Reverse: start counts from the end of the reverse complement, so
    # from = seqlen - start, to = from - length + 1. seqlen is 311850.
    # Row 1 (+): 234942+1, 234942+462.
    # Row 2 (-): 311850-176966=134884, 134884-780+1=134105.
    # Row 3 (-): 311850-243323=68527, 68527-747+1=67781.
    # Row 4 (+): 48850+1, 48850+180.
    # The E= field after the blocks column is the E-value, the score goes in
    # the bits column.
    "last": [
        ("6.6e-56", "424", 234943, 235404, "transmark1", "YgbB"),
        ("1.5e-107", "740", 134884, 134105, "transmark1", "NQRA"),
        ("5.1e-91", "640", 68527, 67781, "transmark1", "NQRA"),
        ("1.2e-07", "107", 48851, 49030, "transmark1", "Fic"),
    ],
    # m8 columns 5 and 6 are E-value and bits, 3 and 4 are used as they are.
    "mmseqs-profile": [
        ("1.211E-114", "346", 134884, 134105, "transmark1", "NQRA"),
        ("5.928E-61", "194", 196781, 196281, "transmark1", "GldM_C"),
        ("2.684E-25", "88", 250384, 250689, "transmark1", "DUF2318"),
        ("3.786E-25", "89", 203270, 202983, "transmark1", "DUF2318"),
    ],
    # Query names are TRAIN.<family>.<n>: NQRA.3, 1-cysPrx_C.12, DUF2318.7
    # and DUF2318.126. Columns are used as for mmseqs-profile.
    "mmseqs-fpw": [
        ("1.211E-114", "346", 134884, 134105, "transmark1", "NQRA"),
        ("5.928E-61", "194", 196781, 196281, "transmark1", "1-cysPrx_C"),
        ("2.684E-25", "88", 250384, 250689, "transmark1", "DUF2318"),
        ("3.786E-25", "89", 203270, 202983, "transmark1", "DUF2318"),
    ],
    # The query is a protein; the trailing .<n> is dropped from the name.
    "tblastn": [
        ("1.15e-18", "73.6", 203270, 202965, "transmark1", "DUF2318"),
        ("1.54e-17", "70.5", 250384, 250644, "transmark1", "DUF2318"),
        ("3.84e-86", "273", 134884, 134105, "transmark1", "NQRA"),
        ("1.40e-04", "33.5", 125398, 125177, "transmark1", "DUF2318"),
    ],
    # The DNA is searched in windows named <target>|<offset>. The fixture has
    # windows at offsets 90000, 0 and 180000, and the offset is added to both
    # coordinates: 44884 + 90000 = 134884, 70387 + 180000 = 250387.
    "diamond-blastx": [
        ("6.54e-91", "290", 134884, 134105, "transmark1", "NQRA"),
        ("3.23e-66", "219", 68527, 67775, "transmark1", "NQRA"),
        ("8.22e-19", "77.8", 250387, 250674, "transmark1", "DUF2318"),
    ],
}

# tool -> list of (row index, first 25 residues of the translated segment,
# residue count). The residues were read from the tool's own aligned protein
# (ORF or gene sequence, or the LAST MAF alignment), not from normalize.
TRANSLATED = {
    "hmmsearch-orfs": [
        (0, "VEDGHLHRFSYIATGGNNVRFIVVK", 99),
        (1, "QLEDDKLHRYEYITEQGIGMRFIAI", 100),
        (2, "WVPSVAVEAIHRQQTLEHGGLQGLR", 82),
        (3, "RMEILAVRAGDGSIRTAFNTCQVCN", 88),
    ],
    "hmmsearch-orfs-fpw": [
        (0, "VEDGHLHRFSYIATGGNNVRFIVVK", 99),
        (1, "QLEDDKLHRYEYITEQGIGMRFIAI", 100),
        (2, "WVPSVAVEAIHRQQTLEHGGLQGLR", 82),
        (3, "RMEILAVRAGDGSIRTAFNTCQVCN", 88),
    ],
    "hmmsearch-pyrodigal": [
        (0, "VEDGHLHRFSYIATGGNNVRFIVVK", 99),
        (1, "RFIAIKKSEGSYGVGLDACDICGPS", 80),
        (2, "VVSADKMNVVYRGLPNPISISLPGV", 168),
        (3, "MQQSGGLAGIRDLGALESAVAQPRM", 69),
    ],
    "last": [
        (0, "IRVGQGYDVHQLQEGADFWLGGIKI", 154),
        (1, "MIKISRGLDIPLEGAPEQSIADAPD", 260),
        (2, "KLRKGLELPVAGAPAQEIHDGPAVR", 249),
        (3, "IRDVGLLASALARPATTVMGAEAYP", 60),
    ],
}

_BASES = "TCAG"
_AAS = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODON = {
    a + b + c: _AAS[16 * i + 4 * j + k]
    for i, a in enumerate(_BASES)
    for j, b in enumerate(_BASES)
    for k, c in enumerate(_BASES)
}


def run_normalize(tool):
    out = subprocess.run(
        [str(TOOLS / tool / "normalize"), str(FIX / "normalize" / tool)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    rows = []
    for line in out.splitlines():
        f = line.split("\t")
        assert len(f) == 6, line
        rows.append((f[0], f[1], int(f[2]), int(f[3]), f[4], f[5]))
    return rows


def load_target():
    return "".join(
        line.strip().upper() for line in MICRO_FA.read_text().splitlines() if not line.startswith(">")
    )


def revcomp(s):
    return s[::-1].translate(str.maketrans("ACGT", "TGCA"))


def translate_region(seq, start, end):
    """Translate the 1-based region; start > end means the reverse strand."""
    dna = seq[start - 1 : end] if start <= end else revcomp(seq[end - 1 : start])
    return "".join(CODON.get(dna[i : i + 3], "X") for i in range(0, len(dna) - 2, 3))


@pytest.mark.parametrize("tool", sorted(EXPECTED))
def test_normalize_output(tool):
    assert run_normalize(tool) == EXPECTED[tool]


@pytest.mark.parametrize("tool", sorted(EXPECTED))
def test_fixture_has_both_strands(tool):
    rows = EXPECTED[tool]
    assert any(r[2] < r[3] for r in rows)
    assert any(r[2] > r[3] for r in rows)


@pytest.mark.parametrize("tool", sorted(TRANSLATED))
def test_coordinates_translate_to_aligned_protein(tool):
    seq = load_target()
    rows = run_normalize(tool)
    for idx, prefix, n_aa in TRANSLATED[tool]:
        _, _, start, end, _, _ = rows[idx]
        protein = translate_region(seq, start, end)
        assert len(protein) == n_aa, (tool, idx)
        assert protein.startswith(prefix), (tool, idx, protein[:25])
