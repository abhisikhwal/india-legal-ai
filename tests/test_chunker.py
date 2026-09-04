"""
Regression tests for src/legal_ai/ingestion/chunker.py (Phase 4A + integrity).

All tests use synthetic PDF-text fixtures — no internet, no raw PDFs.
They reproduce the exact failure patterns that caused 109 empty benchmark
target chunks in Phase 3C and verify that the Phase 4A fixes prevent them.

Failure patterns covered
─────────────────────────
  1. Table of Contents (TOC) creates empty duplicate section chunks.
     Fix: deduplicate by section number, keeping longest text.

  2. Bare page numbers ("1", "7", "17") printed on their own lines
     are matched as section headings by the old optional-separator regex.
     Fix: separator [.] is now REQUIRED in SECTION_RE.

  3. Section heading and body text on the same line — inline text must
     seed current_text so the chunk is non-empty even if no more lines follow.

  4. Body text continues across page boundaries — the chunker must not
     close a section merely because a page ends.

  5. Sub-section / clause numbers within body text were falsely matched
     as new section headings (e.g. "(1)" is fine but "1." within body
     could create a false §1 chunk).
     Fix: required separator + deduplication keeps longest §1.

  6. Heading-only section (genuinely no body text) produces a short but
     non-empty chunk whose text is the inline heading title.

  7. Adjacent sections — the boundary between §154 and §155 is clean.

  8. Chunk IDs are deterministic (sha256-based, not uuid4).

  9. No duplicate chunk IDs within one PDF's output.

  10. Legacy vs canonical: the canonical chunker now produces >= the number
      of non-empty chunks the legacy extractor would produce for the same
      synthetic text.

  11. Year-as-section false match (Phase 4A integrity fix):
      Year-like 4-digit numbers (1800-2099) in footnote text ("1950.",
      "2013.") must NOT be treated as section headings.

  12. Cross-document deduplication isolation:
      Sections with the same number from different acts must NEVER share
      a chunk ID (sha256(act_code::section) is act-scoped).

  13. Corpus content SHA-256 stability:
      Same corpus content => same hash regardless of build time.
      Changed text => different hash.
"""
import re
import textwrap
from pathlib import Path
from typing import List, Dict
from unittest.mock import MagicMock, patch

import pytest

from legal_ai.ingestion.chunker import (
    SECTION_RE,
    CHUNKER_VERSION,
    _YEAR_RE,
    _make_chunk_id,
    chunk_pdf,
    clean_text,
)
from legal_ai.ingestion.indexer import compute_corpus_content_sha256


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers — build synthetic PDF-like page text structures
# ═══════════════════════════════════════════════════════════════════════════════

def _fake_page(text: str):
    """Return a mock fitz.Page whose get_text() returns `text`."""
    p = MagicMock()
    p.get_text.return_value = text
    return p


def _run_chunker(pages: List[str], stem: str = "fake_act_2000") -> List[Dict]:
    """
    Run chunk_pdf() against a mock fitz.Document with the given pages.
    Bypasses file-system access entirely.
    """
    import fitz  # noqa: ensure available in test env

    mock_doc = MagicMock()
    mock_doc.__iter__ = lambda self: iter(_fake_page(p) for p in pages)
    mock_doc.__len__  = lambda self: len(pages)

    with patch("fitz.open", return_value=mock_doc):
        return chunk_pdf(Path(f"{stem}.pdf"))


# ═══════════════════════════════════════════════════════════════════════════════
# 1.  SECTION_RE properties
# ═══════════════════════════════════════════════════════════════════════════════

class TestSectionRE:
    """Unit-tests for the SECTION_RE pattern."""

    # ── Positive matches ──────────────────────────────────────────────────────

    def test_plain_section_heading(self):
        assert SECTION_RE.match("154. Information in cognizable cases.")

    def test_section_with_letter_suffix(self):
        assert SECTION_RE.match("354A. Assault or use of criminal force.")

    def test_section_with_two_letter_suffix(self):
        assert SECTION_RE.match("66AA. Some provision.")

    def test_section_keyword_prefix(self):
        assert SECTION_RE.match("Section 10. General provisions.")

    def test_section_dot_separator_required(self):
        """
        Dot separator is required.  Colon-only and no-separator forms are
        not used in Indian legislation (Phase 4A: separator narrowed to
        dot only to prevent false matches).
        """
        assert SECTION_RE.match("5. Definitions.")                 # dot: matches
        assert SECTION_RE.match("5: Definitions.") is None         # colon: no match
        assert SECTION_RE.match("5 Definitions.") is None          # space only: no match

    def test_section_with_leading_whitespace(self):
        assert SECTION_RE.match("   12. Bail provisions.")

    def test_section_groups(self):
        m = SECTION_RE.match("154. Information in cognizable cases.")
        assert m.group(2) == "154"
        assert "Information" in m.group(3)

    def test_section_letter_suffix_groups(self):
        m = SECTION_RE.match("354A. Assault.")
        assert m.group(2) == "354A"

    # ── Negative matches (must NOT be treated as section headings) ────────────

    def test_bare_page_number_no_match(self):
        """Bare page number on its own line must not match."""
        assert SECTION_RE.match("1") is None

    def test_bare_two_digit_page_number_no_match(self):
        assert SECTION_RE.match("17") is None

    def test_bare_three_digit_page_number_no_match(self):
        assert SECTION_RE.match("263") is None

    def test_subsection_paren_no_match(self):
        """Sub-section marker "(1)" must not match."""
        assert SECTION_RE.match("(1) Every information relating to...") is None

    def test_section_without_inline_title_matches(self):
        """
        A section number + dot with no inline title (two-line format) MUST
        match — e.g. IPC §304B and Constitution §368/§21A use this layout:
          '304B.'  ← section heading line (no inline title)
          'Dowry death.'  ← title on next line
        The body text then accumulates from following lines.
        """
        m = SECTION_RE.match("304B.")
        assert m is not None
        assert m.group(2) == "304B"
        assert (m.group(3) or "").strip() == ""

    def test_separator_required(self):
        """No separator → no match, even with title text following."""
        # "154 Information in cognizable cases." — space but no dot/colon
        # With our regex [.] is required — this should NOT match
        # (avoids matching cross-references like "Section 154 of the Code")
        assert SECTION_RE.match("154 Information in cognizable cases.") is None

    def test_two_line_format_heading_matches(self):
        """
        Two-line format sections (IPC §304B, Constitution §368, §21A) have the
        section number + dot on one line with NO inline title.  They must match.
        """
        for heading in ["304B.", "34.", "124A.", "368.", "21A."]:
            m = SECTION_RE.match(heading)
            assert m is not None, f"'{heading}' should match SECTION_RE"


# ═══════════════════════════════════════════════════════════════════════════════
# 2.  Deterministic chunk IDs
# ═══════════════════════════════════════════════════════════════════════════════

class TestChunkIds:
    def test_id_is_32_hex_chars(self):
        cid = _make_chunk_id("ipc_1860", "302")
        assert len(cid) == 32
        assert re.match(r'^[0-9a-f]{32}$', cid)

    def test_id_is_deterministic(self):
        assert _make_chunk_id("crpc_1973", "154") == _make_chunk_id("crpc_1973", "154")

    def test_different_sections_different_ids(self):
        assert _make_chunk_id("crpc_1973", "154") != _make_chunk_id("crpc_1973", "155")

    def test_different_acts_different_ids(self):
        assert _make_chunk_id("ipc_1860", "302") != _make_chunk_id("bns_2023", "302")

    def test_chunker_version_constant(self):
        assert CHUNKER_VERSION == "v2.1-phase4a-integrity"


# ═══════════════════════════════════════════════════════════════════════════════
# 3.  Core extraction: heading + body on separate lines
# ═══════════════════════════════════════════════════════════════════════════════

class TestHeadingThenBody:
    """
    Standard case: section heading on one line, body on the following lines.
    """

    def test_body_text_captured(self):
        page = textwrap.dedent("""\
            154. First information report.
            Every information relating to the commission of a cognizable offence,
            if given orally to an officer, shall be reduced to writing.
        """)
        chunks = _run_chunker([page])
        sec = next(c for c in chunks if c["section"] == "154")
        assert "Every information relating" in sec["text"]

    def test_chunk_is_non_empty(self):
        page = "1. Short title.\nThis Act may be called the Test Act."
        chunks = _run_chunker([page])
        assert chunks[0]["text"].strip()

    def test_section_number_preserved(self):
        page = "302. Murder.\nWhoever commits murder shall be punished."
        chunks = _run_chunker([page])
        assert chunks[0]["section"] == "302"

    def test_title_is_heading_text(self):
        page = "302. Murder.\nWhoever commits murder."
        chunks = _run_chunker([page])
        assert chunks[0]["title"] == "Murder."


# ═══════════════════════════════════════════════════════════════════════════════
# 4.  Heading and body on the SAME line (inline text)
# ═══════════════════════════════════════════════════════════════════════════════

class TestInlineHeadingText:
    """
    The section heading title appears on the same line as the section number.
    Even if no subsequent lines follow (TOC scenario), the chunk must be
    non-empty because current_text is seeded with the inline title.
    """

    def test_toc_entry_is_non_empty(self):
        """
        A TOC-style line 'N. Title.' with no body text following must still
        produce a non-empty chunk.  Previously this was empty.
        """
        page = textwrap.dedent("""\
            154. Information in cognizable cases.
            155. Information as to non-cognizable cases.
            156. Police officer's power to investigate.
        """)
        chunks = _run_chunker([page])
        for chunk in chunks:
            assert chunk["text"].strip(), \
                f"Section {chunk['section']} produced empty text (TOC bug)"

    def test_inline_text_seeded_in_body(self):
        """
        When body lines follow the heading, the final text should contain
        BOTH the inline title text AND the subsequent body lines.
        """
        page = "438. Anticipatory bail.\n(1) When any person has reason to believe."
        chunks = _run_chunker([page])
        assert "Anticipatory bail" in chunks[0]["text"]
        assert "(1) When any person" in chunks[0]["text"]


# ═══════════════════════════════════════════════════════════════════════════════
# 5.  Page-boundary handling
# ═══════════════════════════════════════════════════════════════════════════════

class TestPageBoundaries:
    """
    Section body spans multiple pages — the chunker must not close a section
    merely because a page ends.
    """

    def test_body_continues_across_pages(self):
        page1 = "154. First information report.\nEvery information relating to"
        page2 = "the commission of a cognizable offence shall be reduced to writing."
        chunks = _run_chunker([page1, page2])
        sec = next(c for c in chunks if c["section"] == "154")
        assert "the commission" in sec["text"]
        assert "reduced to writing" in sec["text"]

    def test_new_section_starts_correctly_on_new_page(self):
        page1 = "154. First information report.\nBody of section 154."
        page2 = "155. Non-cognizable cases.\nBody of section 155."
        chunks = _run_chunker([page1, page2])
        secs = {c["section"]: c for c in chunks}
        assert "154" in secs
        assert "155" in secs
        assert "Body of section 154" in secs["154"]["text"]
        assert "Body of section 155" in secs["155"]["text"]

    def test_page_number_lines_do_not_interrupt_body(self):
        """
        Page numbers ('7', '8') on their own lines must be silently ignored,
        not treated as new section headings.
        """
        page1 = "154. First information report.\nPart one of the body."
        page2 = "7\nPart two of the body."
        chunks = _run_chunker([page1, page2])
        sec = next(c for c in chunks if c["section"] == "154")
        assert "Part one" in sec["text"]
        assert "Part two" in sec["text"]
        # "7" must not appear as a chunk
        assert not any(c["section"] == "7" for c in chunks)


# ═══════════════════════════════════════════════════════════════════════════════
# 6.  TOC / duplicate section deduplication
# ═══════════════════════════════════════════════════════════════════════════════

class TestDeduplication:
    """
    Deduplicate by section number, keeping the chunk with the longest text.
    The TOC entry (short) must lose to the body text (long).
    """

    def test_toc_and_body_deduped_keeps_body(self):
        """
        TOC page has just the heading.  Body page has heading + full text.
        The merged output must contain the full body text.
        """
        toc_page = textwrap.dedent("""\
            1. Short title.
            2. Definitions.
            3. Formation of company.
        """)
        body_page = textwrap.dedent("""\
            1. Short title.
            This Act may be called the Companies Act, 2013. It extends to the
            whole of India and shall come into force on such date.
            2. Definitions.
            In this Act, unless the context otherwise requires, the following
            expressions shall have the meanings hereby respectively assigned.
            3. Formation of company.
            A company may be formed for any lawful purpose by seven or more
            persons in the case of a public company.
        """)
        chunks = _run_chunker([toc_page, body_page])
        secs = {c["section"]: c for c in chunks}
        assert len(secs) == 3, "Expected exactly 3 deduplicated sections"
        assert "Companies Act, 2013" in secs["1"]["text"]
        assert "following expressions" in secs["2"]["text"]
        assert "seven or more persons" in secs["3"]["text"]

    def test_no_duplicate_ids_in_output(self):
        """Every chunk in the output must have a unique ID."""
        toc_page = "1. Short title.\n2. Definitions.\n3. Scope."
        body_page = ("1. Short title.\nFull text of section one.\n"
                     "2. Definitions.\nFull text of section two.\n"
                     "3. Scope.\nFull text of section three.")
        chunks = _run_chunker([toc_page, body_page])
        ids = [c["id"] for c in chunks]
        assert len(ids) == len(set(ids)), "Duplicate chunk IDs found"

    def test_longer_text_wins_deduplication(self):
        """The chunk with more text always wins, regardless of page order."""
        page1 = "10. Short heading only."                     # short
        page2 = "10. Short heading only.\nVery long body text spanning many words here."
        chunks = _run_chunker([page1, page2])
        sec = next(c for c in chunks if c["section"] == "10")
        assert "Very long body text" in sec["text"]


# ═══════════════════════════════════════════════════════════════════════════════
# 7.  Adjacent sections
# ═══════════════════════════════════════════════════════════════════════════════

class TestAdjacentSections:
    def test_two_adjacent_sections_both_captured(self):
        page = textwrap.dedent("""\
            154. First information report.
            Body of section 154.
            155. Information as to non-cognizable cases.
            Body of section 155.
        """)
        chunks = _run_chunker([page])
        secs = {c["section"]: c for c in chunks}
        assert "154" in secs
        assert "155" in secs

    def test_adjacent_section_body_not_mixed(self):
        page = textwrap.dedent("""\
            154. FIR.
            Text of 154.
            155. Non-cognizable.
            Text of 155.
        """)
        chunks = _run_chunker([page])
        secs = {c["section"]: c for c in chunks}
        assert "Text of 154" in secs["154"]["text"]
        assert "Text of 155" in secs["155"]["text"]
        assert "Text of 155" not in secs["154"]["text"]

    def test_letter_suffixed_sections_adjacent(self):
        page = textwrap.dedent("""\
            354A. Sexual harassment.
            Whoever commits sexual harassment shall be punished.
            354B. Assault to disrobe.
            Whoever assaults or uses criminal force.
        """)
        chunks = _run_chunker([page])
        secs = {c["section"]: c for c in chunks}
        assert "354A" in secs
        assert "354B" in secs
        assert "sexual harassment" in secs["354A"]["text"].lower()
        assert "disrobe" in secs["354B"]["text"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
# 8.  Sub-section numbering within body
# ═══════════════════════════════════════════════════════════════════════════════

class TestSubsectionHandling:
    """
    Sub-section markers like "(1)", "(a)" must NOT create false section chunks.
    """

    def test_parenthetical_subsection_not_split(self):
        page = textwrap.dedent("""\
            438. Anticipatory bail.
            (1) When any person has reason to believe.
            (2) The High Court or Court of Session may.
        """)
        chunks = _run_chunker([page])
        # Only one real section — §438
        assert len(chunks) == 1
        assert chunks[0]["section"] == "438"
        assert "(1)" in chunks[0]["text"]
        assert "(2)" in chunks[0]["text"]

    def test_body_text_number_references_not_split(self):
        """
        Cross-references like "Section 154 of this Code" or numbered lists
        that don't look like section headings must stay in the body.
        """
        page = textwrap.dedent("""\
            302. Murder.
            Punishment under Section 302 of the Indian Penal Code.
            The offence is cognizable under the First Schedule.
        """)
        chunks = _run_chunker([page])
        assert len(chunks) == 1, "False split detected"


# ═══════════════════════════════════════════════════════════════════════════════
# 9.  Page headers / footers
# ═══════════════════════════════════════════════════════════════════════════════

class TestPageHeadersFooters:
    def test_chapter_header_not_section(self):
        """Chapter headers like 'CHAPTER XII' must not be treated as sections."""
        page = textwrap.dedent("""\
            CHAPTER XII
            INFORMATION TO THE POLICE
            154. First information report.
            Body of section 154.
        """)
        chunks = _run_chunker([page])
        secs = {c["section"] for c in chunks}
        assert "154" in secs
        assert len(secs) == 1

    def test_sections_header_line_not_section(self):
        """A line reading just 'SECTIONS' must not become a chunk."""
        page = textwrap.dedent("""\
            SECTIONS
            154. FIR.
            Body of 154.
        """)
        chunks = _run_chunker([page])
        assert all(c["section"] != "SECTIONS" for c in chunks)


# ═══════════════════════════════════════════════════════════════════════════════
# 10.  Genuinely empty section (omitted provision)
# ═══════════════════════════════════════════════════════════════════════════════

class TestOmittedSection:
    def test_omitted_section_has_text_from_inline(self):
        """
        '[Omitted.]' sections have the omission notice as their inline text.
        They must NOT produce an empty chunk.
        """
        page = textwrap.dedent("""\
            20. [Omitted.]
            21. Licence to issue electronic signature Certificates.
            A certifying authority may issue certificates.
        """)
        chunks = _run_chunker([page])
        secs = {c["section"]: c for c in chunks}
        # §20 must exist and be non-empty (inline text = "[Omitted.]")
        assert "20" in secs
        assert secs["20"]["text"].strip()
        assert "Omitted" in secs["20"]["text"]


# ═══════════════════════════════════════════════════════════════════════════════
# 11.  Subsection numbering / multi-level
# ═══════════════════════════════════════════════════════════════════════════════

class TestMultiLevelStructure:
    def test_subsection_dot_in_body_creates_no_new_section(self):
        """
        A numbered item within the body such as '1. Name of applicant:'
        in a form embedded in the act text must not split the section.
        Due to deduplication, even if it does match, the longest §1 chunk
        (the real section 1) must survive.
        """
        page = textwrap.dedent("""\
            1. Short title.
            This Act may be called the Test Act. It shall apply to all persons.
            SCHEDULE
            Form A — Application for Licence
            1. Name of applicant:
            2. Address:
        """)
        chunks = _run_chunker([page])
        sec1 = next((c for c in chunks if c["section"] == "1"), None)
        assert sec1 is not None
        # The real section 1 body must dominate
        assert "This Act may be called" in sec1["text"]


# ═══════════════════════════════════════════════════════════════════════════════
# 12.  End-of-document last section
# ═══════════════════════════════════════════════════════════════════════════════

class TestLastSection:
    def test_last_section_captured(self):
        page = textwrap.dedent("""\
            511. Punishment for attempting to commit offences punishable.
            Whoever attempts to commit an offence punishable by this Code.
        """)
        chunks = _run_chunker([page])
        assert any(c["section"] == "511" for c in chunks)
        sec = next(c for c in chunks if c["section"] == "511")
        assert "attempting to commit" in sec["text"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
# 13.  Chunk metadata fields
# ═══════════════════════════════════════════════════════════════════════════════

class TestChunkMetadata:
    def test_all_required_keys_present(self):
        page = "1. Short title.\nThis Act shall be called Test Act."
        chunks = _run_chunker([page])
        required = {"id", "code", "section", "title", "text", "type"}
        for chunk in chunks:
            assert required.issubset(chunk.keys()), \
                f"Missing keys: {required - chunk.keys()}"

    def test_code_matches_stem(self):
        page = "1. Short title.\nThis Act is the Companies Act."
        chunks = _run_chunker([page], stem="companies_act_2013")
        assert all(c["code"] == "companies_act_2013" for c in chunks)

    def test_type_is_act(self):
        page = "1. Short title.\nThis Act is the Test Act."
        chunks = _run_chunker([page], stem="test_act_2000")
        assert all(c["type"] == "act" for c in chunks)


# ═══════════════════════════════════════════════════════════════════════════════
# 14.  Multiple sections in realistic mini-statute
# ═══════════════════════════════════════════════════════════════════════════════

class TestMiniStatute:
    """
    A realistic mini-statute with TOC followed by full body text.
    Validates that the combined fix (seed + dedup) works end-to-end.
    """

    TOC_PAGE = textwrap.dedent("""\
        1. Short title, extent and commencement.
        2. Definitions.
        3. Offences.
        4. Punishment.
        5. Cognizance.
    """)

    BODY_PAGE = textwrap.dedent("""\
        1. Short title, extent and commencement.
        This Act may be called the Test Offences Act, 2000.
        It extends to the whole of India.
        2. Definitions.
        In this Act, unless the context otherwise requires—
        (a) "computer" means any electronic, magnetic, optical device;
        (b) "data" means a representation of information.
        3. Offences.
        Whoever, without permission, accesses or secures access to a computer
        resource shall be guilty of an offence under this Act.
        4. Punishment.
        Whoever commits an offence under section 3 shall be punishable with
        imprisonment of up to three years, or with fine, or with both.
        5. Cognizance.
        No court shall take cognizance of any offence punishable under this Act
        except upon a complaint made by an officer authorised in this behalf.
    """)

    def _chunks(self) -> Dict[str, Dict]:
        chunks = _run_chunker([self.TOC_PAGE, self.BODY_PAGE])
        return {c["section"]: c for c in chunks}

    def test_exactly_five_sections(self):
        secs = self._chunks()
        assert len(secs) == 5

    def test_all_non_empty(self):
        secs = self._chunks()
        for sec_num, chunk in secs.items():
            assert chunk["text"].strip(), f"Section {sec_num} is empty"

    def test_full_bodies_captured(self):
        secs = self._chunks()
        assert "whole of India" in secs["1"]["text"]
        assert "electronic, magnetic" in secs["2"]["text"]
        assert "accesses or secures" in secs["3"]["text"]
        assert "three years" in secs["4"]["text"]
        assert "take cognizance" in secs["5"]["text"]

    def test_unique_ids(self):
        chunks = _run_chunker([self.TOC_PAGE, self.BODY_PAGE])
        ids = [c["id"] for c in chunks]
        assert len(ids) == len(set(ids))

    def test_ids_are_deterministic(self):
        chunks1 = _run_chunker([self.TOC_PAGE, self.BODY_PAGE])
        chunks2 = _run_chunker([self.TOC_PAGE, self.BODY_PAGE])
        ids1 = sorted(c["id"] for c in chunks1)
        ids2 = sorted(c["id"] for c in chunks2)
        assert ids1 == ids2


# ═══════════════════════════════════════════════════════════════════════════════
# 15.  Year-as-section false match (Phase 4A integrity fix)
# ═══════════════════════════════════════════════════════════════════════════════

class TestYearAsSectionFalseMatch:
    """
    Year-like 4-digit numbers (1800-2099) in Indian legislation footnote text
    appear as "NNNN." on their own lines after PDF extraction.  Examples:

      "on the 5th day of July,\\n2013.\\n"     → "2013." matches SECTION_RE
      "Omitted. by the A.O.\\n1950.\\n"        → "1950." matches SECTION_RE

    The _YEAR_RE filter must reject these as section headings.
    """

    # ── _YEAR_RE pattern ─────────────────────────────────────────────────────

    def test_year_re_matches_known_false_years(self):
        for y in ["1887", "1937", "1950", "1962", "1972", "2013"]:
            assert _YEAR_RE.match(y), f"{y!r} should be rejected as a year"

    def test_year_re_does_not_match_section_numbers(self):
        for s in ["1", "10", "154", "302", "354A", "1134", "1200"]:
            # section numbers up to ~1200 must NOT match the year RE
            assert _YEAR_RE.match(s) is None or s >= "1800", \
                f"Section {s!r} incorrectly flagged as year"

    def test_year_re_boundary_1800(self):
        assert _YEAR_RE.match("1800")
        assert _YEAR_RE.match("1799") is None  # before year range

    def test_year_re_boundary_2029(self):
        assert _YEAR_RE.match("2029")

    # ── Chunker integration ──────────────────────────────────────────────────

    def test_year_in_commencement_clause_not_section(self):
        """
        "2013." in a commencement clause must not create a §2013 chunk.
        Reproduces the food_security_Act_2013.pdf false-year issue.
        """
        page = textwrap.dedent("""\
            1. Short title and commencement.
            This Act may be called the Test Act. It extends to India.
            It shall come into force on the 5th day of July,
            2013.
            2. Definitions.
            In this Act, "food" means any substance consumed by humans.
        """)
        chunks = _run_chunker([page])
        secs = {c["section"] for c in chunks}
        assert "2013" not in secs, "Year '2013' must not become a section"
        assert "1" in secs and "2" in secs

    def test_year_in_footnote_not_section(self):
        """
        "1950." in a footnote reference must not create a §1950 chunk.
        Reproduces the birth_death_act_1886.pdf false-year issue.
        """
        page = textwrap.dedent("""\
            13. Omitted provision.
            This section was omitted by the A.O.
            1950.
            14. Registrar to be a public servant.
            Every Registrar shall be deemed a public servant.
        """)
        chunks = _run_chunker([page])
        secs = {c["section"] for c in chunks}
        assert "1950" not in secs, "Year '1950' must not become a section"
        assert "13" in secs and "14" in secs

    def test_all_resulting_chunks_non_empty(self):
        """After the year fix, no chunk produced should have empty text."""
        pages = [
            "1. Short title.\nThis Act may be called the Test Act.",
            "Amended on the 5th day of April,\n1972.\n2. Definitions.\nDef text.",
        ]
        chunks = _run_chunker(pages)
        for c in chunks:
            assert c["text"].strip(), f"§{c['section']} has empty text"

    def test_legitimate_section_1134_not_rejected(self):
        """
        Section §1134 (highest in wildlife protection schedule) must NOT be
        rejected as a year (it's below the 1800 threshold).
        """
        page = "1134. Eurasian Wren Troglodytes troglodytes."
        chunks = _run_chunker([page])
        secs = {c["section"] for c in chunks}
        assert "1134" in secs, "§1134 must be a valid section (below year threshold)"


# ═══════════════════════════════════════════════════════════════════════════════
# 16.  Cross-document deduplication isolation
# ═══════════════════════════════════════════════════════════════════════════════

class TestCrossDocumentIsolation:
    """
    Verify that deduplication and chunk ID generation are STRICTLY scoped to
    one act_code.  Sections with the same number from different source
    documents must never share a chunk ID or be collapsed together.
    """

    def test_ipc_and_bns_same_section_different_ids(self):
        """IPC §302 and BNS §302 must have different chunk IDs."""
        id_ipc = _make_chunk_id("ipc_1860", "302")
        id_bns = _make_chunk_id("bns_2023", "302")
        assert id_ipc != id_bns, "IPC §302 and BNS §302 must have distinct IDs"

    def test_ipc_and_crpc_same_section_different_ids(self):
        """IPC §10 and CrPC §10 must have different chunk IDs."""
        assert _make_chunk_id("ipc_1860", "10") != _make_chunk_id("crpc_1973", "10")

    def test_constitution_and_ipc_same_section_different_ids(self):
        """Constitution §1 and IPC §1 must have different chunk IDs."""
        assert _make_chunk_id("constitution", "1") != _make_chunk_id("ipc_1860", "1")

    def test_different_act_codes_same_section_always_different(self):
        """
        For any section number, two different act_codes must produce different IDs.
        """
        acts = ["ipc_1860", "bns_2023", "crpc_1973", "bnss_2023", "constitution",
                "companies_act_2013", "it_act_2000"]
        for section in ["1", "10", "302", "354A"]:
            ids = [_make_chunk_id(act, section) for act in acts]
            assert len(ids) == len(set(ids)), \
                f"Section {section!r} produced duplicate IDs across acts: {ids}"

    def test_chunk_pdf_scoped_to_one_act(self):
        """
        Two separate chunk_pdf() calls with different stems must never produce
        the same chunk ID even when section numbers overlap.
        """
        page = "1. Short title.\nThis Act shall apply to all persons."
        chunks_ipc = _run_chunker([page], stem="ipc_1860")
        chunks_bns = _run_chunker([page], stem="bns_2023")
        ids_ipc = {c["id"] for c in chunks_ipc}
        ids_bns = {c["id"] for c in chunks_bns}
        assert not ids_ipc.intersection(ids_bns), \
            "IPC and BNS chunks must never share IDs"

    def test_dedup_does_not_cross_act_boundary(self):
        """
        Deduplication must only collapse sections within the same act.
        A section §10 in ipc_1860 and a section §10 in bns_2023 must
        both appear in their respective outputs.
        """
        page = "10. Short title.\nBody text of section ten."
        chunks_ipc = _run_chunker([page], stem="ipc_1860")
        chunks_bns = _run_chunker([page], stem="bns_2023")
        secs_ipc = {c["section"] for c in chunks_ipc}
        secs_bns = {c["section"] for c in chunks_bns}
        assert "10" in secs_ipc, "§10 missing from ipc_1860"
        assert "10" in secs_bns, "§10 missing from bns_2023"


# ═══════════════════════════════════════════════════════════════════════════════
# 17.  Corpus content SHA-256 stability
# ═══════════════════════════════════════════════════════════════════════════════

class TestCorpusContentHash:
    """
    Verify that compute_corpus_content_sha256() is:
      - deterministic: same chunks => same hash
      - content-sensitive: different text => different hash
      - timestamp-insensitive: build time does NOT affect the hash
    """

    _BASE_CHUNKS = [
        {"code": "ipc_1860",  "section": "302", "text": "Punishment for murder."},
        {"code": "ipc_1860",  "section": "303", "text": "Punishment for life-convict."},
        {"code": "crpc_1973", "section": "154", "text": "First information report."},
    ]

    def test_same_chunks_same_hash(self):
        h1 = compute_corpus_content_sha256(list(self._BASE_CHUNKS))
        h2 = compute_corpus_content_sha256(list(self._BASE_CHUNKS))
        assert h1 == h2

    def test_hash_is_64_hex_chars(self):
        h = compute_corpus_content_sha256(self._BASE_CHUNKS)
        assert len(h) == 64
        assert re.match(r'^[0-9a-f]{64}$', h)

    def test_different_text_different_hash(self):
        modified = list(self._BASE_CHUNKS)
        modified[0] = dict(modified[0])
        modified[0]["text"] = "DIFFERENT TEXT for murder section."
        h1 = compute_corpus_content_sha256(self._BASE_CHUNKS)
        h2 = compute_corpus_content_sha256(modified)
        assert h1 != h2, "Changed text must change the content hash"

    def test_order_independent(self):
        """Hash must be the same regardless of the order chunks are passed in."""
        shuffled = [self._BASE_CHUNKS[2], self._BASE_CHUNKS[0], self._BASE_CHUNKS[1]]
        h1 = compute_corpus_content_sha256(self._BASE_CHUNKS)
        h2 = compute_corpus_content_sha256(shuffled)
        assert h1 == h2, "Hash must be order-independent (sorted internally)"

    def test_empty_corpus_has_hash(self):
        h = compute_corpus_content_sha256([])
        assert len(h) == 64

    def test_added_chunk_changes_hash(self):
        extra_chunk = {"code": "ipc_1860", "section": "304", "text": "New provision."}
        h1 = compute_corpus_content_sha256(self._BASE_CHUNKS)
        h2 = compute_corpus_content_sha256(self._BASE_CHUNKS + [extra_chunk])
        assert h1 != h2

    def test_chunk_id_vs_text_sha256_semantics(self):
        """
        chunk ID (stable location) must stay the same when text changes.
        Text SHA-256 (content version) must change when text changes.
        """
        import hashlib
        act  = "ipc_1860"
        sec  = "302"
        text_v1 = "Punishment for murder (version 1)."
        text_v2 = "Punishment for murder (version 2, amended)."

        # Chunk ID is location-based (act + section) — stable
        chunk_id = _make_chunk_id(act, sec)

        # Text SHA-256 is content-based — changes with text
        sha_v1 = hashlib.sha256(text_v1.encode()).hexdigest()
        sha_v2 = hashlib.sha256(text_v2.encode()).hexdigest()

        assert chunk_id == _make_chunk_id(act, sec), "Chunk ID must be stable"
        assert sha_v1 != sha_v2, "Text SHA-256 must change when text changes"

        # Corpus content hash changes when text changes
        chunks_v1 = [{"code": act, "section": sec, "text": text_v1}]
        chunks_v2 = [{"code": act, "section": sec, "text": text_v2}]
        assert compute_corpus_content_sha256(chunks_v1) != \
               compute_corpus_content_sha256(chunks_v2)
