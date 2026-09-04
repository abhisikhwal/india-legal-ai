"""
Benchmark schema constants, taxonomy, and record-level validation.

Phase 3C: separated validation dimensions (provenance_status, semantic_status,
human_review_status), independent expected_intent labelling, router_prediction
as a diagnostic-only field.

IMPORTANT:
  expected_intent  — what a human would classify as the intended information
                     need, mapped to the canonical 10-intent router taxonomy.
                     Must NOT be derived from parse_intent() (circular).
  router_prediction — what parse_intent() actually returns for the query.
                      Diagnostic only; NOT the ground-truth label.
"""
from __future__ import annotations

from typing import Any

# ─── Controlled vocabularies ──────────────────────────────────────────────────

QUERY_TYPES: frozenset[str] = frozenset({
    "definition",        # What does X mean in law?
    "punishment",        # What is the penalty for X?
    "penalty_range",     # Min/max/range of punishment for X
    "procedure",         # How is X investigated / reported / tried?
    "bail",              # Bail conditions, anticipatory bail
    "safeguard",         # Exceptions, defences, rights of the accused
    "statute_lookup",    # Direct text of a specific section
    "offence_scope",     # What acts constitute offence X?
    "cross_reference",   # How do Act A and Act B relate on topic X?
    "general_semantic",  # Open-ended legal question not fitting above
    "no_answer",         # Genuinely unanswerable from current corpus
})

LEGAL_DOMAINS: frozenset[str] = frozenset({
    "criminal",                # IPC, BNS, CrPC, BNSS, POCSO, NDPS, SC/ST …
    "constitutional",          # Constitution, RTI, RTE, RPWD …
    "civil_procedural",        # CPC, Limitation Act, Arbitration, Evidence …
    "corporate",               # Companies Act, Competition, IBC …
    "labour",                  # Industrial Disputes, Minimum Wages, Factories …
    "environment",             # EPA, Water, Air, Wildlife, NGT …
    "information_technology",  # IT Act, Telecom …
    "intellectual_property",   # Copyright, Patents, Trade Marks, Designs …
    "tax",                     # Income Tax, GST, Customs, Excise …
    "financial_regulatory",    # FEMA, PMLA, Benami, Banking Regulation …
    "family",                  # Hindu Marriage, Maintenance …
    "consumer",                # Consumer Protection, Food Safety …
    "other",                   # Everything else
})

DIFFICULTY_LEVELS: frozenset[str] = frozenset({
    "easy",    # Direct wording, strong lexical overlap with heading, single target
    "medium",  # Meaningful paraphrase, moderate distractor risk, indirect legal term
    "hard",    # Colloquial/implicit, cross-reference, spelling error, strong distractors,
               # multiple competing sections, or defensible no-answer challenge
})

VERIFICATION_STATUSES: frozenset[str] = frozenset({
    "candidate",          # Programmatically generated; not yet reviewed
    "source_validated",   # Structural provenance (act + section) confirmed against corpus
    "human_verified",     # Human reviewer confirmed query + ground truth independently
    "rejected",           # Removed from pool; kept for audit trail
})

SPLITS: frozenset[str | None] = frozenset({"dev", "test", None})

# ─── Phase 3B additions ───────────────────────────────────────────────────────

TASK_TYPES: frozenset[str] = frozenset({
    "direct",          # Query reproduces classifier trigger phrase closely
    "paraphrase",      # Different vocabulary; same concept; recognisably legal
    "colloquial",      # Everyday informal phrasing; minimal legal terminology
    "indirect",        # Describes scenario/outcome; does not name legal category
    "typo",            # Deliberate spelling variation in a key term
    "cross_reference", # Explicitly asks about relationship between 2+ provisions
    "ambiguous",       # Legitimately maps to multiple sections with equal plausibility
    "no_answer",       # Unanswerable from the current corpus
})

# Expected intent values must match the active 10-intent router exactly.
# expected_intent is assigned independently from the SEMANTIC PURPOSE of the
# query — it is NOT derived from parse_intent() (which would be circular).
EXPECTED_INTENTS: frozenset[str] = frozenset({
    "punishment",    # Query is asking for the penalty/sentence for an offence
    "penalty_min",   # Query is asking for the MINIMUM punishment for an offence
    "penalty_max",   # Query is asking for the MAXIMUM punishment for an offence
    "penalty_range", # Query is asking for the range of punishment
    "definition",    # Query is asking what a legal concept IS (definitional)
    "offence_scope", # Query is asking what acts constitute an offence
    "statute_text",  # Query is asking for the text of a specific section
    "procedure",     # Query is asking how something is done (process / steps)
    "bail",          # Query is asking about bail conditions
    "rag",           # General legal question not mapping to a specialised intent
})

# ─── Phase 3C: Separated validation dimensions ────────────────────────────────

PROVENANCE_STATUSES: frozenset[str] = frozenset({
    "valid",       # source_document in manifest AND section chunk has non-empty text
    "incomplete",  # section chunk exists in vectorstore but chunk text is empty
                   # (PDF IS extractable; chunker structural issue or short section)
    "invalid",     # source_document not in manifest OR section not found in vectorstore
})

SEMANTIC_STATUSES: frozenset[str] = frozenset({
    "supported",             # source text plausibly supports the query
    "ambiguous",             # source may support the query but with uncertainty
    "wrong_target",          # source section does NOT support the query
    "insufficient_evidence", # source text is empty/unavailable for verification
    "review_required",       # human judgment required to classify
})

HUMAN_REVIEW_STATUSES: frozenset[str] = frozenset({
    "unreviewed",  # no human has reviewed this record
    "approved",    # human reviewer approved the query + expected_targets
    "edited",      # human reviewer made edits
    "rejected",    # human reviewer rejected this record
})

# AI-assisted / non-expert source review (NOT human legal-expert verification).
# Distinct from human_review_status / verification_status='human_verified'.
REVIEW_STATUSES: frozenset[str] = frozenset({
    "unreviewed",           # not yet subjected to AI-assisted source review
    "ai_source_reviewed",   # passed AI-assisted source-evidence review
    "review_required",      # AI review marked uncertain; not evaluable held-out
})

# ─── Required fields ─────────────────────────────────────────────────────────

REQUIRED_FIELDS: tuple[str, ...] = (
    "id",
    "query",
    "expected_targets",       # list[{act, section, source_document, source_chunk_id, source_text_sha256}]
    "task_type",
    "expected_intent",        # Semantic gold label — NOT from parse_intent()
    "router_prediction",      # DIAGNOSTIC: what parse_intent() returns — NOT the gold label
    "query_type",
    "legal_domain",
    "difficulty",
    "answerable",
    "group_id",
    "source_document",
    "source_section",
    "source_basis",
    "split",
    "provenance_status",      # Phase 3C: valid / incomplete / invalid
    "semantic_status",        # Phase 3C: supported / ambiguous / wrong_target / …
    "human_review_status",    # Phase 3C: unreviewed / approved / edited / rejected
    "verification_status",    # Retained for backward compatibility; derived conservatively
    "notes",
)
# review_status is optional for legacy adapters / synthetic fixtures.
# When present it must be one of REVIEW_STATUSES.

# Fields required within each expected_targets entry
TARGET_FIELDS: tuple[str, ...] = (
    "act",
    "section",
    "source_document",
    "source_chunk_id",       # UUID from current vectorstore build; null until validated
    "source_text_sha256",    # SHA256 of chunk text; null if text is empty or not validated
)

# ─── Difficulty rubric ────────────────────────────────────────────────────────

DIFFICULTY_RUBRIC: dict[str, str] = {
    "easy": (
        "Terminology strongly overlaps the source section heading or first sentence. "
        "Query is direct and legal-vocabulary-rich. "
        "Single unambiguous target. "
        "Would be trivially answered by keyword search on the heading."
    ),
    "medium": (
        "Query uses a meaningful paraphrase or indirect legal phrasing. "
        "Lexical overlap with section heading is moderate. "
        "One or more adjacent/related sections may compete as distractors. "
        "Still uses recognisably legal vocabulary."
    ),
    "hard": (
        "Query is colloquial, implicit, or uses non-standard phrasing. "
        "OR: cross-reference requiring knowledge of multiple sections/Acts. "
        "OR: deliberate spelling variation in a key term. "
        "OR: strong distractor sections exist. "
        "OR: query is ambiguous between two plausible sections. "
        "OR: no-answer challenge where plausible sections exist but do not answer."
    ),
}

# ─── Empty-string SHA256 constant ─────────────────────────────────────────────
# source_text_sha256 matching this value must NOT be treated as valid provenance.
SHA256_EMPTY_STRING = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


# ─── Record-level validation ──────────────────────────────────────────────────

class SchemaError(Exception):
    """Raised when a benchmark record fails schema validation."""


def validate_target(target: Any, *, record_id: str = "?") -> list[str]:
    """Validate a single expected_targets entry."""
    errors: list[str] = []
    if not isinstance(target, dict):
        return [f"Record {record_id}: expected_targets item must be a dict"]
    for field in TARGET_FIELDS:
        if field not in target:
            errors.append(f"Record {record_id}: expected_targets item missing '{field}'")
    if "act" in target and not (isinstance(target["act"], str) and target["act"].strip()):
        errors.append(f"Record {record_id}: target 'act' must be a non-empty string")
    if "section" in target and not (isinstance(target["section"], str) and target["section"].strip()):
        errors.append(f"Record {record_id}: target 'section' must be a non-empty string")
    # source_text_sha256 must not be the SHA256 of empty string if treated as valid
    sha = target.get("source_text_sha256")
    if sha == SHA256_EMPTY_STRING:
        errors.append(
            f"Record {record_id}: source_text_sha256 is SHA256 of empty string — "
            f"must be null if no text is available"
        )
    return errors


def validate_record(rec: dict[str, Any], *, record_idx: int = -1) -> list[str]:
    """
    Validate one benchmark record against the Phase 3C schema.

    Returns a list of human-readable error strings (empty = valid).
    Does NOT check corpus references — that is validator.py's job.
    """
    errors: list[str] = []
    loc = f"Record {rec.get('id', f'[idx={record_idx}]')}"
    rid = str(rec.get("id", "?"))

    # Required fields present
    for field in REQUIRED_FIELDS:
        if field not in rec:
            errors.append(f"{loc}: missing required field '{field}'")

    if errors:
        return errors   # skip type checks if fields are missing

    # id: non-empty string
    if not isinstance(rec["id"], str) or not rec["id"].strip():
        errors.append(f"{loc}: 'id' must be a non-empty string")

    # query: non-empty string
    if not isinstance(rec["query"], str) or not rec["query"].strip():
        errors.append(f"{loc}: 'query' must be a non-empty string")

    # expected_targets: list
    if not isinstance(rec["expected_targets"], list):
        errors.append(f"{loc}: 'expected_targets' must be a list")
    else:
        for t in rec["expected_targets"]:
            errors.extend(validate_target(t, record_id=rid))

    # task_type
    if rec.get("task_type") not in TASK_TYPES:
        errors.append(f"{loc}: invalid task_type '{rec.get('task_type')}'.")

    # expected_intent (semantic gold label)
    if rec.get("expected_intent") not in EXPECTED_INTENTS:
        errors.append(f"{loc}: invalid expected_intent '{rec.get('expected_intent')}'.")

    # router_prediction (diagnostic; same vocabulary)
    if rec.get("router_prediction") not in EXPECTED_INTENTS:
        errors.append(f"{loc}: invalid router_prediction '{rec.get('router_prediction')}'.")

    # expected_intent must NOT equal router_prediction for ALL records
    # (only a warning if they're always the same — diagnostic check, not error)

    # query_type
    if rec.get("query_type") not in QUERY_TYPES:
        errors.append(f"{loc}: invalid query_type '{rec.get('query_type')}'.")

    # legal_domain
    if rec.get("legal_domain") not in LEGAL_DOMAINS:
        errors.append(f"{loc}: invalid legal_domain '{rec.get('legal_domain')}'.")

    # difficulty
    if rec.get("difficulty") not in DIFFICULTY_LEVELS:
        errors.append(f"{loc}: invalid difficulty '{rec.get('difficulty')}'.")

    # answerable: bool
    if not isinstance(rec.get("answerable"), bool):
        errors.append(f"{loc}: 'answerable' must be a boolean")

    # group_id: non-empty string
    if not isinstance(rec.get("group_id"), str) or not rec.get("group_id", "").strip():
        errors.append(f"{loc}: 'group_id' must be a non-empty string")

    # Phase 3C status fields
    if rec.get("provenance_status") not in PROVENANCE_STATUSES:
        errors.append(f"{loc}: invalid provenance_status '{rec.get('provenance_status')}'.")
    if rec.get("semantic_status") not in SEMANTIC_STATUSES:
        errors.append(f"{loc}: invalid semantic_status '{rec.get('semantic_status')}'.")
    if rec.get("human_review_status") not in HUMAN_REVIEW_STATUSES:
        errors.append(f"{loc}: invalid human_review_status '{rec.get('human_review_status')}'.")

    # AI-assisted source review status (optional on older artifacts; required in pool)
    if "review_status" in rec and rec.get("review_status") not in REVIEW_STATUSES:
        errors.append(f"{loc}: invalid review_status '{rec.get('review_status')}'.")

    # verification_status (backward compat)
    if rec.get("verification_status") not in VERIFICATION_STATUSES:
        errors.append(f"{loc}: invalid verification_status '{rec.get('verification_status')}'.")

    # Never confuse AI source review with human verification
    if rec.get("verification_status") == "human_verified" and rec.get("review_status") == "ai_source_reviewed":
        # Allowed only if a separate human approval also set human_review_status=approved
        if rec.get("human_review_status") != "approved":
            errors.append(
                f"{loc}: verification_status='human_verified' is invalid for "
                "AI-assisted source review without human_review_status='approved'."
            )

    # split
    if rec.get("split") not in SPLITS:
        errors.append(f"{loc}: invalid split '{rec.get('split')}'.")

    # no-answer consistency
    if rec.get("answerable") is False:
        if rec.get("task_type") != "no_answer":
            errors.append(f"{loc}: answerable=false but task_type is not 'no_answer'")
        if rec.get("query_type") != "no_answer":
            errors.append(f"{loc}: answerable=false but query_type is not 'no_answer'")
        if rec.get("expected_targets"):
            errors.append(f"{loc}: answerable=false but expected_targets is non-empty")

    # positive-answer consistency
    if rec.get("answerable") is True:
        if not rec.get("expected_targets"):
            errors.append(f"{loc}: answerable=true but expected_targets is empty")
        if rec.get("source_section") is None:
            errors.append(f"{loc}: answerable=true but source_section is null")

    # human_verified must never be set automatically
    if rec.get("human_review_status") == "approved":
        if rec.get("verification_status") == "human_verified":
            # This is only valid if set through the import_csv --mark-verified path
            pass  # allowed but should not be set by builder
    if rec.get("verification_status") == "human_verified" and rec.get("human_review_status") != "approved":
        errors.append(
            f"{loc}: verification_status='human_verified' but human_review_status != 'approved'. "
            "These must be consistent."
        )

    return errors


def validate_records(records: list[dict], *, raise_on_error: bool = False) -> list[str]:
    """Validate a list of records. Returns all error messages."""
    all_errors: list[str] = []
    for idx, rec in enumerate(records):
        errs = validate_record(rec, record_idx=idx)
        if raise_on_error and errs:
            raise SchemaError(errs[0])
        all_errors.extend(errs)
    return all_errors
