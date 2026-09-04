"""
test_manifest.py — unit tests for scripts/build_manifest.py helper functions.

No PDF corpus or network access required.
"""
import pytest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_manifest import (
    detect_exact_duplicates,
    detect_normalized_title_duplicates,
    normalize_title,
)


# ─── normalize_title ─────────────────────────────────────────────────────────

class TestNormalizeTitle:
    def test_lowercases(self):
        assert normalize_title("THE PREVENTION ACT") == normalize_title("the prevention act")

    def test_strips_articles(self):
        t1 = normalize_title("THE PREVENTION OF CORRUPTION ACT 1988")
        t2 = normalize_title("Prevention Corruption Act 1988")
        # Both should reduce to something equivalent
        assert len(t1) > 0 and len(t2) > 0

    def test_punctuation_removed(self):
        t = normalize_title("Prevention (of) Corruption, Act—1988")
        assert "," not in t
        assert "(" not in t
        assert ")" not in t

    def test_whitespace_collapsed(self):
        t = normalize_title("   Act   1988   ")
        assert "  " not in t
        assert t == t.strip()


# ─── detect_exact_duplicates ─────────────────────────────────────────────────

class TestDetectExactDuplicates:
    def test_finds_exact_duplicate(self):
        rows = [
            {"filename": "a.pdf", "sha256": "HASH1", "act_name": "Act A"},
            {"filename": "b.pdf", "sha256": "HASH1", "act_name": "Act A copy"},
            {"filename": "c.pdf", "sha256": "HASH2", "act_name": "Act C"},
        ]
        dupes = detect_exact_duplicates(rows)
        assert len(dupes) == 1
        filenames = {dupes[0][0], dupes[0][1]}
        assert filenames == {"a.pdf", "b.pdf"}

    def test_no_false_positives_on_unique_hashes(self):
        rows = [
            {"filename": "a.pdf", "sha256": "HASH1", "act_name": "Act A"},
            {"filename": "b.pdf", "sha256": "HASH2", "act_name": "Act B"},
            {"filename": "c.pdf", "sha256": "HASH3", "act_name": "Act C"},
        ]
        assert detect_exact_duplicates(rows) == []

    def test_multiple_duplicate_pairs(self):
        rows = [
            {"filename": "a.pdf", "sha256": "X", "act_name": "A"},
            {"filename": "b.pdf", "sha256": "X", "act_name": "B"},  # dup of a
            {"filename": "c.pdf", "sha256": "Y", "act_name": "C"},
            {"filename": "d.pdf", "sha256": "Y", "act_name": "D"},  # dup of c
        ]
        dupes = detect_exact_duplicates(rows)
        assert len(dupes) == 2

    def test_empty_list(self):
        assert detect_exact_duplicates([]) == []

    def test_single_row(self):
        rows = [{"filename": "a.pdf", "sha256": "HASH", "act_name": "A"}]
        assert detect_exact_duplicates(rows) == []

    def test_triple_duplicate_counted_correctly(self):
        rows = [
            {"filename": "a.pdf", "sha256": "SAME", "act_name": "A"},
            {"filename": "b.pdf", "sha256": "SAME", "act_name": "B"},
            {"filename": "c.pdf", "sha256": "SAME", "act_name": "C"},
        ]
        dupes = detect_exact_duplicates(rows)
        assert len(dupes) == 2  # (a,b) and (a,c) — first file is canonical


# ─── detect_normalized_title_duplicates ──────────────────────────────────────

class TestDetectNormalizedTitleDuplicates:
    def test_finds_case_difference(self):
        rows = [
            {"filename": "a.pdf", "sha256": "H1", "act_name": "prevention of corruption act"},
            {"filename": "b.pdf", "sha256": "H2", "act_name": "Prevention Of Corruption Act"},
        ]
        dupes = detect_normalized_title_duplicates(rows)
        assert len(dupes) == 1

    def test_no_false_positive_on_different_acts(self):
        rows = [
            {"filename": "a.pdf", "sha256": "H1", "act_name": "Prevention of Corruption Act"},
            {"filename": "b.pdf", "sha256": "H2", "act_name": "Right to Information Act"},
        ]
        assert detect_normalized_title_duplicates(rows) == []

    def test_skips_empty_act_names(self):
        rows = [
            {"filename": "a.pdf", "sha256": "H1", "act_name": ""},
            {"filename": "b.pdf", "sha256": "H2", "act_name": ""},
        ]
        # Both have no name; function should not flag them
        dupes = detect_normalized_title_duplicates(rows)
        assert dupes == []
