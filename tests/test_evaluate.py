"""
test_evaluate.py — unit tests for evaluation section-matching logic.

Validates that the Phase 2A fix correctly prevents substring false positives.
No vectorstore or Ollama required.
"""
import pytest
import pandas as pd
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate import section_in_results, rank_of_correct, _section_matches


# ─── _section_matches (low-level) ────────────────────────────────────────────

class TestSectionMatches:
    """Phase 2A fix: word-boundary check prevents substring false positives."""

    def test_exact_match(self):
        assert _section_matches("379", "379")

    def test_section_in_text_format(self):
        assert _section_matches("Section 379", "379")

    def test_no_match_prefix_digit(self):
        """1379 must NOT match 379."""
        assert not _section_matches("1379", "379")

    def test_no_match_suffix_digit(self):
        """3790 must NOT match 379."""
        assert not _section_matches("3790", "379")

    def test_no_match_suffix_letter(self):
        """379A must NOT match 379 (they are legally distinct)."""
        assert not _section_matches("379A", "379")

    def test_no_match_prefix_letter(self):
        """A379 must NOT match 379."""
        assert not _section_matches("A379", "379")

    def test_section_surrounded_by_spaces(self):
        assert _section_matches("  379  ", "379")

    def test_multidigit_section(self):
        assert _section_matches("302", "302")
        assert not _section_matches("1302", "302")
        assert not _section_matches("3020", "302")

    def test_single_digit_section(self):
        assert _section_matches("14", "14")
        assert not _section_matches("140", "14")
        assert not _section_matches("114", "14")


# ─── section_in_results ──────────────────────────────────────────────────────

def make_df(rows):
    return pd.DataFrame(rows)


class TestSectionInResults:
    def test_exact_match_hit(self):
        df = make_df([{"section": "379", "code": "ipc_1860", "title": "Theft"}])
        assert section_in_results(df, "ipc_1860", ["379"], top_k=1)

    def test_no_false_positive_substring_1379(self):
        df = make_df([{"section": "1379", "code": "ipc_1860", "title": "X"}])
        assert not section_in_results(df, "ipc_1860", ["379"], top_k=1)

    def test_no_false_positive_substring_3790(self):
        df = make_df([{"section": "3790", "code": "ipc_1860", "title": "X"}])
        assert not section_in_results(df, "ipc_1860", ["379"], top_k=1)

    def test_no_false_positive_suffix_letter(self):
        df = make_df([{"section": "379A", "code": "ipc_1860", "title": "X"}])
        assert not section_in_results(df, "ipc_1860", ["379"], top_k=1)

    def test_multiple_acceptable_sections(self):
        df = make_df([{"section": "417", "code": "ipc_1860", "title": "Cheating"}])
        assert section_in_results(df, "ipc_1860", ["420", "417"], top_k=1)

    def test_wrong_act_code_misses(self):
        df = make_df([{"section": "379", "code": "bns_2023", "title": "Theft"}])
        assert not section_in_results(df, "ipc_1860", ["379"], top_k=1)

    def test_none_act_code_matches_any(self):
        df = make_df([{"section": "379", "code": "bns_2023", "title": "Theft"}])
        assert section_in_results(df, None, ["379"], top_k=1)

    def test_top_k_respected(self):
        df = make_df([
            {"section": "999", "code": "ipc_1860", "title": "Other"},
            {"section": "379", "code": "ipc_1860", "title": "Theft"},
        ])
        # Only top-1 is checked; correct answer is at rank 2
        assert not section_in_results(df, "ipc_1860", ["379"], top_k=1)
        assert section_in_results(df, "ipc_1860", ["379"], top_k=2)

    def test_empty_dataframe(self):
        assert not section_in_results(pd.DataFrame(), "ipc_1860", ["379"], top_k=5)

    def test_none_dataframe(self):
        assert not section_in_results(None, "ipc_1860", ["379"], top_k=5)


# ─── rank_of_correct ─────────────────────────────────────────────────────────

class TestRankOfCorrect:
    def test_first_rank(self):
        df = make_df([
            {"section": "379", "code": "ipc_1860", "title": "Theft"},
            {"section": "302", "code": "ipc_1860", "title": "Murder"},
        ])
        assert rank_of_correct(df, "ipc_1860", ["379"]) == 1

    def test_second_rank(self):
        df = make_df([
            {"section": "302", "code": "ipc_1860", "title": "Murder"},
            {"section": "379", "code": "ipc_1860", "title": "Theft"},
        ])
        assert rank_of_correct(df, "ipc_1860", ["379"]) == 2

    def test_not_found_returns_none(self):
        df = make_df([{"section": "999", "code": "ipc_1860", "title": "Unknown"}])
        assert rank_of_correct(df, "ipc_1860", ["379"]) is None

    def test_empty_df_returns_none(self):
        assert rank_of_correct(pd.DataFrame(), "ipc_1860", ["379"]) is None

    def test_no_substring_false_positive_in_rank(self):
        """1379 must NOT count as rank-1 hit for expected section 379."""
        df = make_df([
            {"section": "1379", "code": "ipc_1860", "title": "X"},
            {"section": "379",  "code": "ipc_1860", "title": "Theft"},
        ])
        rank = rank_of_correct(df, "ipc_1860", ["379"])
        assert rank == 2, f"Expected rank 2 (not 1), got {rank}"
