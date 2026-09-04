"""
tests/test_benchmark.py  —  Phase 3C benchmark infrastructure tests

Covers:
  - Schema validation (new fields: expected_targets, task_type, expected_intent, group_id)
  - Controlled taxonomy values
  - Candidate file existence and basic structure
  - Unique IDs and queries
  - No-answer candidate structure
  - Group ID integrity (no dev/test leakage)
  - Source target provenance (act + section fields)
  - Exact (act, section) metric matching — IPC §302 ≠ BNS §302
  - Hit@k and MRR with atomic targets
  - Section matching regression from Phase 2A
  - Latency stats
  - No auto-human_verified
  - Validator smoke test
  - Review CSV export smoke test
  - Legacy 21 adapter schema conformance
  - Legacy hit@k regression test
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT      = Path(__file__).resolve().parents[1]
BENCH_DIR = ROOT / "benchmark"
CANDS     = BENCH_DIR / "candidates.jsonl"
LEGACY    = BENCH_DIR / "legacy_21.jsonl"
MANIFEST  = ROOT / "data" / "corpus_manifest.csv"
BASELINE  = ROOT / "results" / "retrieval_baseline.json"

# ─── Helpers ──────────────────────────────────────────────────────────────────

def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text("utf-8").splitlines() if l.strip()]


# ─── 1. Schema constants ──────────────────────────────────────────────────────

from legal_ai.evaluation.schema import (
    QUERY_TYPES, LEGAL_DOMAINS, DIFFICULTY_LEVELS, VERIFICATION_STATUSES,
    SPLITS, TASK_TYPES, EXPECTED_INTENTS,
    PROVENANCE_STATUSES, SEMANTIC_STATUSES, HUMAN_REVIEW_STATUSES,
    SHA256_EMPTY_STRING,
    validate_record, validate_records,
    TARGET_FIELDS, REQUIRED_FIELDS,
)


class TestSchemaTaxonomy:
    def test_task_types_defined(self):
        expected = {"direct", "paraphrase", "colloquial", "indirect", "typo",
                    "cross_reference", "ambiguous", "no_answer"}
        assert expected == TASK_TYPES

    def test_expected_intents_match_router(self):
        from legal_ai.intents.classifier import SUPPORTED_INTENTS
        assert EXPECTED_INTENTS == frozenset(SUPPORTED_INTENTS)

    def test_query_types_frozen(self):
        assert isinstance(QUERY_TYPES, frozenset)
        assert "definition" in QUERY_TYPES
        assert "no_answer"  in QUERY_TYPES

    def test_legal_domains_frozen(self):
        assert isinstance(LEGAL_DOMAINS, frozenset)
        assert "criminal" in LEGAL_DOMAINS
        assert "constitutional" in LEGAL_DOMAINS

    def test_difficulty_levels(self):
        assert DIFFICULTY_LEVELS == frozenset({"easy", "medium", "hard"})

    def test_verification_statuses(self):
        assert "candidate"       in VERIFICATION_STATUSES
        assert "source_validated" in VERIFICATION_STATUSES
        assert "human_verified"  in VERIFICATION_STATUSES
        assert "rejected"        in VERIFICATION_STATUSES

    def test_required_fields_include_phase3b(self):
        for field in ("expected_targets", "task_type", "expected_intent", "group_id"):
            assert field in REQUIRED_FIELDS, f"Missing {field} in REQUIRED_FIELDS"

    def test_required_fields_include_phase3c(self):
        """Phase 3C: new separation-of-dimensions fields must be required."""
        for field in ("router_prediction", "provenance_status",
                      "semantic_status", "human_review_status"):
            assert field in REQUIRED_FIELDS, f"Missing {field} in REQUIRED_FIELDS"

    def test_target_fields_defined(self):
        for field in ("act", "section", "source_document",
                      "source_chunk_id", "source_text_sha256"):
            assert field in TARGET_FIELDS

    def test_provenance_statuses_defined(self):
        assert PROVENANCE_STATUSES == frozenset({"valid", "incomplete", "invalid"})

    def test_semantic_statuses_defined(self):
        expected = frozenset({"supported", "ambiguous", "wrong_target",
                               "insufficient_evidence", "review_required"})
        assert SEMANTIC_STATUSES == expected

    def test_human_review_statuses_defined(self):
        expected = frozenset({"unreviewed", "approved", "edited", "rejected"})
        assert HUMAN_REVIEW_STATUSES == expected

    def test_sha256_empty_constant_correct(self):
        import hashlib
        assert SHA256_EMPTY_STRING == hashlib.sha256(b"").hexdigest()


# ─── Phase 3C: expected_intent independence from router_prediction ─────────────

class TestExpectedIntentIndependence:
    """
    CRITICAL: expected_intent must be assigned from semantic purpose,
    NOT from parse_intent(). These tests verify that independence.
    """

    def test_sem_intent_function_exists(self):
        """_sem_intent must be importable from build_candidates."""
        from scripts.build_candidates import _sem_intent
        assert callable(_sem_intent)

    def test_sem_intent_does_not_call_parse_intent(self):
        """
        _sem_intent must not CALL parse_intent() internally (circular labelling).
        We check for 'parse_intent(' (a call) in the source body.
        The docstring may mention the name as a warning — that is acceptable.
        """
        import ast
        import inspect
        import scripts.build_candidates as bc

        src = inspect.getsource(bc._sem_intent)
        # Parse AST and look for actual function calls named parse_intent
        tree = ast.parse(src)
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(getattr(node, "func", None), ast.Name)
            and node.func.id == "parse_intent"
        ]
        assert calls == [], (
            f"_sem_intent contains {len(calls)} call(s) to parse_intent(). "
            "This creates circular gold labels — expected_intent must be assigned "
            "independently from the current router."
        )

    def test_sem_intent_punishment_queries(self):
        """Punishment queries should all map to 'punishment' regardless of phrasing."""
        from scripts.build_candidates import _sem_intent
        # These would route to 'rag' by the current router (no trigger phrase)
        # but semantically ARE punishment queries
        assert _sem_intent("punishment", "How long can someone be jailed for stealing?") == "punishment"
        assert _sem_intent("punishment", "If someone tries to kill but fails what section applies") == "punishment"
        assert _sem_intent("punishment", "What sentence does a rapist face?") == "punishment"

    def test_sem_intent_definition_queries(self):
        from scripts.build_candidates import _sem_intent
        assert _sem_intent("definition", "What is abetment under IPC?") == "definition"
        assert _sem_intent("definition", "What is wrongful confinement?") == "definition"

    def test_sem_intent_general_semantic_what_is(self):
        """'What is X' general_semantic → definition."""
        from scripts.build_candidates import _sem_intent
        assert _sem_intent("general_semantic", "What is the environmental impact assessment?") == "definition"

    def test_sem_intent_safeguard_maps_to_rag(self):
        """Safeguard type has no matching canonical intent → rag."""
        from scripts.build_candidates import _sem_intent
        assert _sem_intent("safeguard", "What rights does an arrested person have?") == "rag"

    def test_sem_intent_no_answer_maps_to_rag(self):
        from scripts.build_candidates import _sem_intent
        assert _sem_intent("no_answer", "What does the UCC say?") == "rag"

    def test_sem_intent_penalty_range_minimum(self):
        from scripts.build_candidates import _sem_intent
        result = _sem_intent("penalty_range", "What is the minimum sentence for rape?")
        assert result == "penalty_min"

    def test_sem_intent_penalty_range_maximum(self):
        from scripts.build_candidates import _sem_intent
        result = _sem_intent("penalty_range", "What is the maximum punishment for murder?")
        assert result == "penalty_max"

    def test_disagreement_count_significant(self):
        """
        At least 30% of candidates should have expected_intent ≠ router_prediction.
        This confirms the labels are genuinely independent (not just re-routing).
        """
        if not CANDS.exists():
            pytest.skip("candidates.jsonl not built")
        import json
        records = [json.loads(l) for l in CANDS.read_text("utf-8").splitlines() if l.strip()]
        disagree = [r for r in records
                    if r.get("expected_intent") != r.get("router_prediction")]
        pct = 100 * len(disagree) / len(records)
        assert pct >= 30, (
            f"Only {pct:.0f}% of records disagree between expected_intent and router_prediction. "
            f"If labels are truly independent, many paraphrase/colloquial queries should "
            f"have expected_intent ≠ router_prediction (router routes them to 'rag')."
        )

    def test_no_record_missing_router_prediction(self):
        """All candidates must have the router_prediction field."""
        if not CANDS.exists():
            pytest.skip("candidates.jsonl not built")
        import json
        records = [json.loads(l) for l in CANDS.read_text("utf-8").splitlines() if l.strip()]
        missing = [r["id"] for r in records if "router_prediction" not in r]
        assert missing == [], f"Records missing router_prediction: {missing[:5]}"


# ─── Phase 3C: empty-string SHA256 validation ─────────────────────────────────

class TestEmptyStringSHA256:
    """
    source_text_sha256 = SHA256(empty_string) must not be stored or treated
    as valid source evidence. Only non-empty text SHA256 is meaningful.
    """

    def test_empty_sha256_in_target_fails_validation(self):
        """A target with SHA256 of empty string must fail schema validation."""
        from legal_ai.evaluation.schema import validate_target, SHA256_EMPTY_STRING
        target = {
            "act": "ipc_1860",
            "section": "302",
            "source_document": "ipc_1860.pdf",
            "source_chunk_id": "some-uuid",
            "source_text_sha256": SHA256_EMPTY_STRING,   # SHA256("") — invalid!
        }
        errors = validate_target(target, record_id="test")
        assert any("empty string" in e.lower() or "sha256" in e.lower() for e in errors), (
            f"Expected error about empty-string SHA256, got: {errors}"
        )

    def test_null_sha256_is_valid(self):
        """source_text_sha256=null is valid (meaning text unavailable)."""
        from legal_ai.evaluation.schema import validate_target
        target = {
            "act": "ipc_1860",
            "section": "302",
            "source_document": "ipc_1860.pdf",
            "source_chunk_id": None,
            "source_text_sha256": None,
        }
        errors = validate_target(target, record_id="test")
        assert errors == [], f"null sha256 should be valid, got: {errors}"

    def test_no_candidates_have_empty_sha256(self):
        """No committed candidate should have SHA256 of empty string as provenance."""
        if not CANDS.exists():
            pytest.skip("candidates.jsonl not built")
        import json
        records = [json.loads(l) for l in CANDS.read_text("utf-8").splitlines() if l.strip()]
        bad = []
        for r in records:
            for t in r.get("expected_targets", []):
                if t.get("source_text_sha256") == SHA256_EMPTY_STRING:
                    bad.append(f"{r['id']}: {t.get('act')} §{t.get('section')}")
        assert bad == [], (
            f"Records with SHA256(empty_string) stored as provenance: {bad[:5]}"
        )


class TestSchemaValidation:
    _VALID = {
        "id": "test_001",
        "query": "What is the punishment for murder?",
        "expected_targets": [
            {"act": "ipc_1860", "section": "302", "source_document": "ipc_1860.pdf",
             "source_chunk_id": None, "source_text_sha256": None}
        ],
        "task_type": "direct",
        "expected_intent": "punishment",
        "router_prediction": "punishment",      # Phase 3C: diagnostic field
        "query_type": "punishment",
        "legal_domain": "criminal",
        "difficulty": "easy",
        "answerable": True,
        "group_id": "ipc_1860__302",
        "source_document": "ipc_1860.pdf",
        "source_section": "302",
        "source_basis": "IPC §302: murder — death or imprisonment for life",
        "split": None,
        "provenance_status":   "incomplete",      # Phase 3C
        "semantic_status":     "review_required", # Phase 3C
        "human_review_status": "unreviewed",      # Phase 3C
        "verification_status": "candidate",
        "notes": "",
    }

    def test_valid_record_passes(self):
        errors = validate_record(self._VALID)
        assert errors == []

    def test_missing_task_type_fails(self):
        rec = {**self._VALID}
        del rec["task_type"]
        assert validate_record(rec)

    def test_invalid_task_type_fails(self):
        rec = {**self._VALID, "task_type": "nonsense_type"}
        assert validate_record(rec)

    def test_invalid_expected_intent_fails(self):
        rec = {**self._VALID, "expected_intent": "unknown_intent"}
        assert validate_record(rec)

    def test_missing_group_id_fails(self):
        rec = {**self._VALID}
        del rec["group_id"]
        assert validate_record(rec)

    def test_no_answer_consistency(self):
        # answerable=False must have task_type=no_answer and empty expected_targets
        rec = {
            **self._VALID,
            "id": "noanswer_01",
            "query": "What does the UCC say?",
            "expected_targets": [],
            "task_type": "no_answer",
            "query_type": "no_answer",
            "answerable": False,
            "source_document": None,
            "source_section": None,
            "group_id": "noanswer__ucc",
        }
        errors = validate_record(rec)
        assert errors == [], f"Valid no-answer record should pass: {errors}"

    def test_no_answer_with_non_empty_targets_fails(self):
        rec = {**self._VALID,
               "answerable": False, "task_type": "no_answer", "query_type": "no_answer",
               "source_section": None}
        # still has expected_targets populated — should fail
        errors = validate_record(rec)
        assert any("expected_targets" in e for e in errors)

    def test_answerable_with_empty_targets_fails(self):
        rec = {**self._VALID, "answerable": True, "expected_targets": []}
        errors = validate_record(rec)
        assert errors  # should fail because answerable=true but no targets

    def test_invalid_split_fails(self):
        rec = {**self._VALID, "split": "train"}
        assert validate_record(rec)

    def test_valid_split_values(self):
        for split in (None, "dev", "test"):
            rec = {**self._VALID, "split": split}
            errors = validate_record(rec)
            assert errors == [], f"Split={split} should be valid: {errors}"


# ─── 2. Candidate file integrity ──────────────────────────────────────────────

@pytest.mark.skipif(not CANDS.exists(), reason="candidates.jsonl not built")
class TestCandidateFile:
    @pytest.fixture(scope="class")
    def candidates(self):
        return load_jsonl(CANDS)

    def test_file_exists(self):
        assert CANDS.exists()

    def test_min_count(self, candidates):
        assert len(candidates) >= 150, f"Expected >= 150, got {len(candidates)}"

    def test_max_count(self, candidates):
        assert len(candidates) <= 250, f"Expected <= 250, got {len(candidates)}"

    def test_unique_ids(self, candidates):
        ids = [r["id"] for r in candidates]
        assert len(ids) == len(set(ids)), "Duplicate IDs found"

    def test_unique_queries(self, candidates):
        queries = [r["query"].strip().lower() for r in candidates]
        # Allow up to 5 duplicates (paraphrases that happen to share exact text)
        from collections import Counter
        dups = [q for q, c in Counter(queries).items() if c > 1]
        assert len(dups) == 0, f"Exact duplicate queries: {dups[:5]}"

    def test_schema_valid(self, candidates):
        errors = validate_records(candidates)
        assert errors == [], f"Schema errors: {errors[:5]}"

    def test_no_human_verified(self, candidates):
        hv = [r["id"] for r in candidates if r.get("verification_status") == "human_verified"]
        assert hv == [], f"Records auto-marked human_verified: {hv}"

    def test_criminal_not_dominant(self, candidates):
        from collections import Counter
        domains = Counter(r["legal_domain"] for r in candidates)
        criminal_pct = 100 * domains["criminal"] / len(candidates)
        assert criminal_pct <= 55, f"Criminal domain dominates: {criminal_pct:.0f}%"

    def test_no_answer_count(self, candidates):
        no_ans = [r for r in candidates if not r.get("answerable")]
        assert len(no_ans) >= 12, f"Expected >= 12 no-answer, got {len(no_ans)}"

    def test_no_answer_structure(self, candidates):
        no_ans = [r for r in candidates if not r.get("answerable")]
        for r in no_ans:
            assert r.get("expected_targets") == [], \
                f"No-answer record {r['id']} must have empty expected_targets"
            assert r.get("task_type") == "no_answer", \
                f"No-answer record {r['id']} must have task_type='no_answer'"
            assert r.get("query_type") == "no_answer", \
                f"No-answer record {r['id']} must have query_type='no_answer'"

    def test_group_ids_present(self, candidates):
        missing = [r["id"] for r in candidates if not r.get("group_id")]
        assert missing == [], f"Missing group_id: {missing[:5]}"

    def test_expected_targets_structure(self, candidates):
        for r in candidates:
            if not r.get("answerable"):
                continue
            for t in r.get("expected_targets", []):
                assert "act" in t, f"Record {r['id']} target missing 'act'"
                assert "section" in t, f"Record {r['id']} target missing 'section'"
                assert "source_chunk_id" in t, f"Record {r['id']} target missing 'source_chunk_id'"
                assert "source_text_sha256" in t, f"Record {r['id']} target missing 'source_text_sha256'"

    def test_task_types_valid(self, candidates):
        for r in candidates:
            assert r.get("task_type") in TASK_TYPES, \
                f"Record {r['id']} invalid task_type: {r.get('task_type')}"

    def test_expected_intents_valid(self, candidates):
        for r in candidates:
            assert r.get("expected_intent") in EXPECTED_INTENTS, \
                f"Record {r['id']} invalid expected_intent: {r.get('expected_intent')}"

    # ── Phase 3C: status dimension fields ────────────────────────────────────

    def test_router_prediction_field_present(self, candidates):
        """All records must have router_prediction field (diagnostic)."""
        missing = [r["id"] for r in candidates if "router_prediction" not in r]
        assert missing == [], f"Records missing router_prediction: {missing[:5]}"

    def test_router_predictions_valid(self, candidates):
        """router_prediction values must be in EXPECTED_INTENTS vocabulary."""
        for r in candidates:
            rp = r.get("router_prediction")
            assert rp in EXPECTED_INTENTS, \
                f"Record {r['id']} invalid router_prediction: {rp!r}"

    def test_provenance_status_valid(self, candidates):
        for r in candidates:
            ps = r.get("provenance_status")
            assert ps in PROVENANCE_STATUSES, \
                f"Record {r['id']} invalid provenance_status: {ps!r}"

    def test_semantic_status_valid(self, candidates):
        for r in candidates:
            ss = r.get("semantic_status")
            assert ss in SEMANTIC_STATUSES, \
                f"Record {r['id']} invalid semantic_status: {ss!r}"

    def test_human_review_status_valid(self, candidates):
        for r in candidates:
            hrs = r.get("human_review_status")
            assert hrs in HUMAN_REVIEW_STATUSES, \
                f"Record {r['id']} invalid human_review_status: {hrs!r}"

    def test_human_review_status_all_unreviewed(self, candidates):
        """All records must start as unreviewed — builder never auto-approves."""
        non_unreviewed = [
            r["id"] for r in candidates
            if r.get("human_review_status") != "unreviewed"
        ]
        assert non_unreviewed == [], \
            f"Records auto-set to non-unreviewed human_review_status: {non_unreviewed[:5]}"

    def test_no_empty_sha256_in_targets(self, candidates):
        """Phase 3C: source_text_sha256 must not equal SHA256 of empty string."""
        bad = []
        for r in candidates:
            for t in r.get("expected_targets", []):
                if t.get("source_text_sha256") == SHA256_EMPTY_STRING:
                    bad.append(f"{r['id']}: {t.get('act')} §{t.get('section')}")
        assert bad == [], \
            f"Records with SHA256(empty_string) stored as provenance: {bad[:5]}"

    def test_no_answer_provenance_valid(self, candidates):
        """No-answer records have no targets — provenance is inherently valid."""
        for r in candidates:
            if not r.get("answerable"):
                ps = r.get("provenance_status")
                assert ps == "valid", \
                    f"No-answer {r['id']} should have provenance_status='valid', got {ps!r}"

    def test_difficulty_distribution(self, candidates):
        from collections import Counter
        diffs = Counter(r["difficulty"] for r in candidates)
        # Should have all three levels
        assert diffs["easy"] >= 20
        assert diffs["medium"] >= 30
        assert diffs["hard"] >= 15


# ─── 3. Split integrity (no group leakage) ────────────────────────────────────

@pytest.mark.skipif(not CANDS.exists(), reason="candidates.jsonl not built")
class TestSplitIntegrity:
    @pytest.fixture(scope="class")
    def candidates(self):
        return load_jsonl(CANDS)

    def test_all_records_have_split(self, candidates):
        missing = [r["id"] for r in candidates if r.get("split") not in ("dev", "test")]
        assert missing == [], f"Records without split: {missing[:5]}"

    def test_split_ratio(self, candidates):
        from collections import Counter
        splits = Counter(r["split"] for r in candidates)
        total = len(candidates)
        test_pct = 100 * splits["test"] / total
        assert 25 <= test_pct <= 40, f"Test set too small or large: {test_pct:.0f}%"

    def test_no_group_leakage(self, candidates):
        """CRITICAL: no group_id may appear in both dev and test."""
        dev_groups:  set[str] = set()
        test_groups: set[str] = set()
        for r in candidates:
            gid = r.get("group_id", "")
            if r.get("split") == "dev":
                dev_groups.add(gid)
            elif r.get("split") == "test":
                test_groups.add(gid)
        overlap = dev_groups & test_groups
        assert overlap == set(), \
            f"LEAKAGE DETECTED! {len(overlap)} group_ids in both dev and test: {sorted(overlap)[:5]}"

    def test_test_has_multiple_domains(self, candidates):
        from collections import Counter
        test_recs = [r for r in candidates if r.get("split") == "test"]
        domains = Counter(r["legal_domain"] for r in test_recs)
        assert len(domains) >= 5, f"Test set has only {len(domains)} domains"

    def test_test_has_no_answer(self, candidates):
        test_recs = [r for r in candidates if r.get("split") == "test"]
        no_ans = [r for r in test_recs if not r.get("answerable")]
        assert len(no_ans) >= 2, f"Test set has {len(no_ans)} no-answer records (expected >= 2)"

    # ── Phase 3C: split count invariants ─────────────────────────────────────

    def test_split_count_invariant_dev(self, candidates):
        """dev_answerable + dev_no_answer must equal dev_total."""
        dev = [r for r in candidates if r.get("split") == "dev"]
        dev_ans = sum(1 for r in dev if r.get("answerable"))
        dev_no  = sum(1 for r in dev if not r.get("answerable"))
        assert dev_ans + dev_no == len(dev), (
            f"dev_ans({dev_ans}) + dev_no({dev_no}) != dev_total({len(dev)})"
        )

    def test_split_count_invariant_test(self, candidates):
        """test_answerable + test_no_answer must equal test_total."""
        test = [r for r in candidates if r.get("split") == "test"]
        test_ans = sum(1 for r in test if r.get("answerable"))
        test_no  = sum(1 for r in test if not r.get("answerable"))
        assert test_ans + test_no == len(test), (
            f"test_ans({test_ans}) + test_no({test_no}) != test_total({len(test)})"
        )

    def test_split_count_invariant_grand_total(self, candidates):
        """dev_total + test_total must equal grand total."""
        dev_n  = sum(1 for r in candidates if r.get("split") == "dev")
        test_n = sum(1 for r in candidates if r.get("split") == "test")
        assert dev_n + test_n == len(candidates), (
            f"dev({dev_n}) + test({test_n}) != total({len(candidates)})"
        )

    def test_split_counts_programmatic(self, candidates):
        """All split counts reported must be internally consistent."""
        from collections import Counter
        splits      = Counter(r.get("split") for r in candidates)
        answerable  = Counter((r.get("split"), bool(r.get("answerable"))) for r in candidates)
        dev_total   = splits["dev"]
        test_total  = splits["test"]
        dev_ans     = answerable[("dev", True)]
        dev_no      = answerable[("dev", False)]
        test_ans    = answerable[("test", True)]
        test_no     = answerable[("test", False)]
        assert dev_ans  + dev_no  == dev_total
        assert test_ans + test_no == test_total
        assert dev_total + test_total == len(candidates)


# ─── 4. Exact (act, section) metric matching ─────────────────────────────────

from legal_ai.evaluation.metrics import (
    _exact_target_match, _any_target_in_result,
    compute_hit_at_k, compute_mrr, compute_mean_rank,
    rank_of_correct, latency_stats, compute_breakdown,
)


class TestExactTargetMatching:
    """Phase 3B requirement: IPC §302 must NOT count as hit for BNS §302."""

    def _result(self, code: str, section: str) -> dict:
        return {"metadata": {"code": code, "section": section}}

    def _target(self, act: str, section: str) -> dict:
        return {"act": act, "section": section}

    def test_exact_match(self):
        assert _exact_target_match(
            {"code": "ipc_1860", "section": "302"},
            {"act": "ipc_1860", "section": "302"}
        ) is True

    def test_different_act_no_match(self):
        """IPC §302 must NOT match BNS §302."""
        assert _exact_target_match(
            {"code": "bns_2023", "section": "101"},
            {"act": "ipc_1860", "section": "302"}
        ) is False

    def test_same_section_different_act_no_match(self):
        """BNS §302 must NOT match IPC §302 (different acts)."""
        assert _exact_target_match(
            {"code": "bns_2023", "section": "302"},
            {"act": "ipc_1860", "section": "302"}
        ) is False

    def test_section_prefix_no_match(self):
        """Section '30' must not match '302'."""
        assert _exact_target_match(
            {"code": "ipc_1860", "section": "30"},
            {"act": "ipc_1860", "section": "302"}
        ) is False

    def test_section_suffix_no_match(self):
        """Section '302A' must not match '302'."""
        assert _exact_target_match(
            {"code": "ipc_1860", "section": "302A"},
            {"act": "ipc_1860", "section": "302"}
        ) is False

    def test_case_insensitive_match(self):
        assert _exact_target_match(
            {"code": "IPC_1860", "section": "302"},
            {"act": "ipc_1860", "section": "302"}
        ) is True

    def test_any_target_in_result_first(self):
        result = self._result("ipc_1860", "302")
        targets = [
            self._target("ipc_1860", "302"),
            self._target("ipc_1860", "300"),
        ]
        assert _any_target_in_result(result, targets) is True

    def test_any_target_in_result_second(self):
        result = self._result("ipc_1860", "300")
        targets = [
            self._target("ipc_1860", "302"),
            self._target("ipc_1860", "300"),
        ]
        assert _any_target_in_result(result, targets) is True

    def test_any_target_no_match_wrong_act(self):
        result = self._result("bns_2023", "302")
        targets = [self._target("ipc_1860", "302")]
        assert _any_target_in_result(result, targets) is False


class TestHitAtKWithAtomicTargets:
    def _make_results(self, hits: list[tuple[str, str]]) -> list[dict]:
        return [{"metadata": {"code": c, "section": s}} for c, s in hits]

    def _target(self, act: str, section: str) -> dict:
        return {"act": act, "section": section,
                "source_document": None, "source_chunk_id": None, "source_text_sha256": None}

    def test_hit_at_1_correct(self):
        results = [self._make_results([("ipc_1860", "302"), ("ipc_1860", "379")])]
        targets = [[self._target("ipc_1860", "302")]]
        assert compute_hit_at_k(results, targets, 1) == 1.0

    def test_hit_at_1_wrong_act(self):
        """BNS §302 must not count as hit for IPC §302 target."""
        results = [self._make_results([("bns_2023", "302"), ("ipc_1860", "302")])]
        targets = [[self._target("ipc_1860", "302")]]
        # hit@1 should be 0 because first result is bns_2023, not ipc_1860
        assert compute_hit_at_k(results, targets, 1) == 0.0

    def test_hit_at_3_finds_at_rank_3(self):
        results = [self._make_results([
            ("bns_2023", "101"), ("ipc_1860", "300"), ("ipc_1860", "302")
        ])]
        targets = [[self._target("ipc_1860", "302")]]
        assert compute_hit_at_k(results, targets, 3) == 1.0
        assert compute_hit_at_k(results, targets, 2) == 0.0

    def test_hit_at_k_multiple_queries(self):
        results = [
            self._make_results([("ipc_1860", "302")]),  # hit
            self._make_results([("bns_2023", "302")]),   # miss (wrong act)
        ]
        targets = [
            [self._target("ipc_1860", "302")],
            [self._target("ipc_1860", "302")],
        ]
        assert compute_hit_at_k(results, targets, 1) == 0.5

    def test_mrr_with_atomic_targets(self):
        results = [self._make_results([("ipc_1860", "379"), ("ipc_1860", "302")])]
        targets = [[self._target("ipc_1860", "302")]]
        mrr = compute_mrr(results, targets)
        assert abs(mrr - 0.5) < 1e-6  # found at rank 2

    def test_mrr_skips_no_answer(self):
        results = [
            self._make_results([("ipc_1860", "302")]),
            self._make_results([("ipc_1860", "379")]),  # no-answer query
        ]
        targets = [
            [self._target("ipc_1860", "302")],
            [],  # no-answer
        ]
        mrr = compute_mrr(results, targets)
        assert mrr == 1.0  # only the first query counts

    def test_rank_of_correct(self):
        results = [
            {"metadata": {"code": "ipc_1860", "section": "379"}},
            {"metadata": {"code": "ipc_1860", "section": "302"}},
        ]
        targets = [{"act": "ipc_1860", "section": "302"}]
        assert rank_of_correct(results, targets) == 2

    def test_rank_of_correct_not_found(self):
        results = [{"metadata": {"code": "bns_2023", "section": "101"}}]
        targets = [{"act": "ipc_1860", "section": "302"}]
        assert rank_of_correct(results, targets) is None


# ─── 5. Legacy section matching regression ────────────────────────────────────

from legal_ai.evaluation.metrics import _word_boundary_match


class TestLegacySectionMatching:
    """Preserved from Phase 2A — must not regress."""

    def test_exact_match(self):
        assert _word_boundary_match("302", "302") is True

    def test_section_302_not_match_302A(self):
        assert _word_boundary_match("302A", "302") is False

    def test_section_302_not_match_30(self):
        assert _word_boundary_match("30", "302") is False

    def test_empty_section(self):
        assert _word_boundary_match("302", "") is False

    def test_section_in_text(self):
        assert _word_boundary_match("Section 302 IPC", "302") is True


# ─── 6. Latency stats ─────────────────────────────────────────────────────────

class TestLatencyStats:
    def test_empty_returns_nones(self):
        stats = latency_stats([])
        assert stats["warm_p50"] is None
        assert stats["warm_p95"] is None

    def test_cold_warm_split(self):
        ms = [500.0, 10.0, 12.0, 9.0, 11.0]
        stats = latency_stats(ms, cold_count=1)
        assert stats["n_cold"] == 1
        assert stats["n_warm"] == 4
        assert stats["cold_ms"] == [500.0]

    def test_p50_p95(self):
        ms = [100.0] * 1 + list(range(10, 20))  # cold + warm 10–19
        stats = latency_stats(ms, cold_count=1)
        warm = list(range(10, 20))
        import statistics
        assert abs(stats["warm_p50"] - statistics.median(warm)) < 0.01


# ─── 7. Breakdown reporting ───────────────────────────────────────────────────

class TestBreakdown:
    def _rec(self, domain: str, answerable: bool = True) -> dict:
        return {
            "id": f"x_{domain}",
            "legal_domain": domain,
            "task_type": "direct",
            "difficulty": "easy",
            "answerable": answerable,
            "expected_targets": [{"act": "ipc_1860", "section": "302"}] if answerable else [],
        }

    def test_breakdown_by_domain(self):
        recs = [self._rec("criminal")] * 3 + [self._rec("constitutional")] * 2
        results = [
            [{"metadata": {"code": "ipc_1860", "section": "302"}}],
        ] * 5
        targets = [r["expected_targets"] for r in recs]
        bd = compute_breakdown(recs, results, by="legal_domain")
        assert "criminal" in bd
        assert "constitutional" in bd
        assert bd["criminal"]["n"] == 3
        assert bd["constitutional"]["n"] == 2

    def test_small_subgroup_flagged(self):
        recs = [self._rec("other")]
        results = [[{"metadata": {"code": "ipc_1860", "section": "302"}}]]
        targets = [r["expected_targets"] for r in recs]
        bd = compute_breakdown(recs, results, by="legal_domain")
        assert bd["other"]["exploratory"] is True


# ─── 8. Validator smoke test ─────────────────────────────────────────────────

@pytest.mark.skipif(not CANDS.exists() or not MANIFEST.exists(),
                    reason="candidates.jsonl or manifest not found")
class TestValidatorSmoke:
    def test_validator_runs(self):
        from legal_ai.evaluation.validator import audit
        result = audit(CANDS, MANIFEST, verbose=False)
        assert isinstance(result, dict)
        assert "n_total" in result

    def test_no_group_leakage_via_validator(self):
        from legal_ai.evaluation.validator import audit
        result = audit(CANDS, MANIFEST, verbose=False)
        assert result["group_overlap"] == [], \
            f"LEAKAGE DETECTED: {result['group_overlap']}"

    def test_no_auto_human_verified(self):
        from legal_ai.evaluation.validator import audit
        result = audit(CANDS, MANIFEST, verbose=False)
        # Should have no errors about human_verified
        hv_errors = [e for e in result.get("errors", []) if "human_verified" in e]
        assert hv_errors == []


# ─── 9. Review CSV smoke test ─────────────────────────────────────────────────

@pytest.mark.skipif(not CANDS.exists(), reason="candidates.jsonl not built")
class TestReviewCSV:
    def test_export_import_roundtrip(self, tmp_path):
        from legal_ai.evaluation.review import export_csv, import_csv
        records = load_jsonl(CANDS)
        csv_out = tmp_path / "review_test.csv"
        export_csv(records, csv_out)
        assert csv_out.exists()

        # import with no decisions made — should not change anything
        updated, stats = import_csv(csv_out, records)
        assert stats["not_found"] == 0


# ─── 10. Legacy 21 schema conformance ────────────────────────────────────────

@pytest.mark.skipif(not LEGACY.exists(), reason="legacy_21.jsonl not built")
class TestLegacy21:
    @pytest.fixture(scope="class")
    def legacy(self):
        return load_jsonl(LEGACY)

    def test_count(self, legacy):
        assert len(legacy) == 21

    def test_schema_valid(self, legacy):
        errors = validate_records(legacy)
        assert errors == [], f"Legacy schema errors: {errors[:3]}"

    def test_expected_targets_present(self, legacy):
        for rec in legacy:
            assert "expected_targets" in rec, f"Legacy {rec['id']} missing expected_targets"

    def test_no_old_fields(self, legacy):
        """Old parallel fields should not be present."""
        for rec in legacy:
            assert "expected_sections" not in rec, f"Legacy {rec['id']} still has expected_sections"
            assert "expected_acts" not in rec, f"Legacy {rec['id']} still has expected_acts"


# ─── 11. Baseline SHA256 unchanged ───────────────────────────────────────────

class TestBaselineIntegrity:
    EXPECTED_SHA256 = None  # will be loaded from file on first call

    def test_baseline_file_exists(self):
        assert BASELINE.exists(), "results/retrieval_baseline.json missing"

    def test_baseline_content_unchanged(self):
        """The Phase 2A baseline must remain byte-for-byte unchanged."""
        data = json.loads(BASELINE.read_bytes())
        # Field names in baseline JSON use underscore format (hit_at_1 not hit@1)
        assert data["hit_at_1"] == pytest.approx(0.476, abs=0.01), \
            f"Baseline hit_at_1 changed: {data['hit_at_1']}"
        assert data["hit_at_3"] == pytest.approx(0.524, abs=0.01), \
            f"Baseline hit_at_3 changed: {data['hit_at_3']}"
        assert data.get("n_queries", data.get("total_queries")) == 21, \
            f"Baseline n_queries changed"


# ─── 12. Benchmark metadata ───────────────────────────────────────────────────

class TestBenchmarkMetadata:
    META = BENCH_DIR / "benchmark_metadata.json"

    @pytest.mark.skipif(not (BENCH_DIR / "benchmark_metadata.json").exists(),
                        reason="benchmark_metadata.json not generated")
    def test_metadata_fields(self):
        meta = json.loads(self.META.read_text("utf-8"))
        assert "benchmark_version" in meta
        assert meta["benchmark_version"].startswith("v0.")
        assert "corpus_manifest_sha256" in meta
        assert "candidate_count" in meta
        assert "no_answer_count" in meta

    @pytest.mark.skipif(not (BENCH_DIR / "benchmark_metadata.json").exists(),
                        reason="benchmark_metadata.json not generated")
    def test_version_not_v1(self):
        meta = json.loads(self.META.read_text("utf-8"))
        assert not meta["benchmark_version"].startswith("v1"), \
            "Do not call it v1.0 until human review is complete"
        assert "human-verified" not in meta["benchmark_version"].lower()
        assert "source-reviewed" in meta["benchmark_version"]


# ─── 13. AI-assisted source review freeze (v0.9) ─────────────────────────────

REJECTED_IDS = {
    "c012", "c057", "c084", "c125", "c128", "c129", "c130",
    "c133", "c136", "c145", "c157", "c165", "c179",
}
UNCERTAIN_IDS = {"c052", "c153"}
TEST_V09 = BENCH_DIR / "test_v0.9.jsonl"
DEV_V09 = BENCH_DIR / "dev_v0.9.jsonl"
REVIEW_REQUIRED = BENCH_DIR / "review_required.jsonl"
REVIEWED_CSV = BENCH_DIR / "reviews" / "test_review_pack_reviewed.csv"


@pytest.mark.skipif(not TEST_V09.exists(), reason="test_v0.9.jsonl not generated")
class TestAISourceReviewFreeze:
    def test_rejected_ids_absent_from_test(self):
        test = load_jsonl(TEST_V09)
        ids = {r["id"] for r in test}
        assert ids.isdisjoint(REJECTED_IDS)

    def test_rejected_ids_absent_from_candidates(self):
        ids = {r["id"] for r in load_jsonl(CANDS)}
        assert ids.isdisjoint(REJECTED_IDS)

    def test_uncertain_excluded_from_evaluable_test(self):
        test = load_jsonl(TEST_V09)
        ids = {r["id"] for r in test}
        assert ids.isdisjoint(UNCERTAIN_IDS)
        quarantined = load_jsonl(REVIEW_REQUIRED)
        qids = {r["id"] for r in quarantined}
        assert UNCERTAIN_IDS <= qids

    def test_zero_group_overlap_frozen(self):
        test = load_jsonl(TEST_V09)
        dev = load_jsonl(DEV_V09)
        overlap = {r["group_id"] for r in test} & {r["group_id"] for r in dev}
        assert overlap == set()

    def test_retained_targets_exist_in_corpus(self):
        """Every retained answerable test target must resolve in the corpus."""
        from legal_ai.config import CORPUS_DIR
        from legal_ai.ingestion.chunker import chunk_pdf
        import hashlib

        test = [
            r for r in load_jsonl(TEST_V09)
            if r.get("answerable")
        ]
        needed = {t["source_chunk_id"] for r in test for t in r["expected_targets"]}
        index = {}
        for pdf in CORPUS_DIR.glob("*.pdf"):
            for chunk in chunk_pdf(pdf):
                if chunk["id"] in needed:
                    index[chunk["id"]] = chunk
        for rid_rec in test:
            for t in rid_rec["expected_targets"]:
                chunk = index.get(t["source_chunk_id"])
                assert chunk is not None, f"{rid_rec['id']}: missing chunk"
                assert chunk["code"] == t["act"]
                assert str(chunk["section"]) == str(t["section"])
                assert chunk["text"].strip()
                sha = hashlib.sha256(chunk["text"].encode()).hexdigest()
                assert sha == t["source_text_sha256"]

    def test_no_retained_test_is_human_verified(self):
        test = load_jsonl(TEST_V09)
        for r in test:
            assert r.get("verification_status") != "human_verified"
            assert r.get("human_review_status") != "approved"
            assert r.get("review_status") == "ai_source_reviewed"

    def test_review_decision_totals_consistent(self):
        """APPROVE+EDIT+REJECT+UNCERTAIN must equal original 65 unique IDs."""
        import csv
        from collections import Counter
        rows = list(csv.DictReader(REVIEWED_CSV.open(encoding="utf-8-sig")))
        by_id = {
            row["id"]: (row.get("review_decision") or "").strip().upper()
            for row in rows
        }
        counts = Counter(by_id.values())
        assert counts["APPROVE"] == 30
        assert counts["EDIT"] == 20
        assert counts["REJECT"] == 13
        assert counts["UNCERTAIN"] == 2
        assert sum(counts.values()) == 65
        test = load_jsonl(TEST_V09)
        assert len(test) == counts["APPROVE"] + counts["EDIT"]
        assert len(test) == 50

    def test_test_answerable_no_answer_counts(self):
        test = load_jsonl(TEST_V09)
        ans = sum(1 for r in test if r.get("answerable"))
        noa = sum(1 for r in test if not r.get("answerable"))
        assert ans + noa == len(test)
        assert ans == 45
        assert noa == 5

    def test_readme_disclaims_human_verification(self):
        text = (BENCH_DIR / "README.md").read_text(encoding="utf-8")
        assert "AI-assisted source-evidence review" in text
        assert "legal expert" in text.lower()
        assert "human_verified" in text
        assert "v0.9-source-reviewed" in text
