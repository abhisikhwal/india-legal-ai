"""
test_chunking.py — unit tests for chunking helpers in app/backend/statutes.py.

Tests are self-contained: no PDF corpus required.
"""
import re
import pytest
from app.backend.statutes import clean_text, clean_title, SECTION_RE


# ─── clean_text ───────────────────────────────────────────────────────────────

class TestCleanText:
    def test_collapses_whitespace(self):
        assert clean_text("  hello   world  ") == "hello world"

    def test_collapses_newlines(self):
        assert clean_text("hello\n\n\nworld") == "hello world"

    def test_collapses_tabs(self):
        assert clean_text("hello\t\tworld") == "hello world"

    def test_empty_string(self):
        assert clean_text("") == ""

    def test_already_clean(self):
        assert clean_text("clean text") == "clean text"

    def test_unicode_preserved(self):
        assert clean_text("सेक्शन  १") == "सेक्शन १"


# ─── clean_title ─────────────────────────────────────────────────────────────

class TestCleanTitle:
    def test_returns_raw_title_when_long_enough(self):
        result = clean_title("Prevention of Corruption", "some text here")
        assert result == "Prevention of Corruption"

    def test_fallback_to_first_line_when_title_too_short(self):
        result = clean_title("", "Long first line from body text\nSecond line")
        assert result == "Long first line from body text"

    def test_fallback_to_text_slice_when_no_good_line(self):
        result = clean_title("", "x\ny\nz")
        assert len(result) > 0

    def test_strips_raw_title(self):
        result = clean_title("  Good Title  ", "other text")
        assert result == "Good Title"

    def test_short_raw_title_uses_fallback(self):
        # Title shorter than 5 chars triggers fallback
        result = clean_title("hi", "A much longer fallback line")
        assert result == "A much longer fallback line"


# ─── SECTION_RE ──────────────────────────────────────────────────────────────

class TestSectionRegex:
    """SECTION_RE should match standard Indian Act section numbering."""

    @pytest.mark.parametrize("line,expected_section", [
        ("1. Short title",             "1"),
        ("2A. Definitions.",           "2A"),
        ("Section 3. Powers",          "3"),    # "Section N." format
        ("10B. Procedure for trial",   "10B"),
        ("45. Offences by companies",  "45"),
        ("100A. Insertion",            "100A"),  # Phase 4A: hyphens not in Indian legislation
        ("379. Punishment for theft",  "379"),   # Phase 4A: separator [.] now required
    ])
    def test_valid_section_lines(self, line, expected_section):
        m = SECTION_RE.match(line)
        assert m is not None, f"Should have matched: {line!r}"
        assert m.group(2) == expected_section, \
            f"Expected section {expected_section!r}, got {m.group(2)!r}"

    @pytest.mark.parametrize("line", [
        "Whoever commits",
        "PROVIDED THAT the following",
        "",
        "   ",
        "CHAPTER I",
        "(a) the court may",
    ])
    def test_no_false_positives(self, line):
        assert SECTION_RE.match(line) is None, \
            f"Should NOT have matched: {line!r}"
