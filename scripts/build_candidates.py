"""
scripts/build_candidates.py  —  Phase 3B candidate generator
=============================================================

Deterministically writes:
  benchmark/legacy_21.jsonl   — Phase 2A 21-query sanity-check set (migrated to new schema)
  benchmark/candidates.jsonl  — Hardened candidate pool v0.1-candidate

Schema (Phase 3C):
  id, query, expected_targets[{act,section,source_document,source_chunk_id,source_text_sha256}],
  task_type, expected_intent, router_prediction, query_type, legal_domain, difficulty,
  answerable, group_id, source_document, source_section, source_basis,
  split, provenance_status, semantic_status, human_review_status, verification_status, notes

CRITICAL:
  expected_intent   — Semantic gold label: what the query IS ASKING FOR, assigned
                      independently from the canonical 10-intent taxonomy.
                      DO NOT derive from parse_intent() — that is circular.
  router_prediction — DIAGNOSTIC ONLY: what parse_intent() returns for the query.

source_chunk_id and source_text_sha256 are populated by validate_sources.py.
provenance_status and semantic_status are updated by validate_sources.py.

Run:
  python scripts/build_candidates.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

# Ensure project root on path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legal_ai.intents.classifier import parse_intent

BENCHMARK_DIR = ROOT / "benchmark"
BENCHMARK_DIR.mkdir(exist_ok=True)

# ─── Corpus filename and act-code corrections ─────────────────────────────────
# Maps the short codes used in candidate tuples → actual corpus filename and code.
# Source document filenames must match the corpus_manifest.csv exactly (case-sensitive).
# Act codes must match the `code` metadata stored in the vectorstore chunks
# (= pdf_path.stem.lower() per ingestion/chunker.py).

_FILENAME_MAP: dict[str, str] = {
    "constitution.pdf":              "Constitution.pdf",
    "pocso_act_2012.pdf":            "pocso_2012.pdf",
    "arbitration_act_1996.pdf":      "arbi_concil_act_1996.pdf",
    "evidence_act_1872.pdf":         "evidence_act_1860.pdf",
    "specific_relief_act_1963.pdf":  "spl_relief_act_1963.pdf",
    "id_act_1947.pdf":               "industrial_disputes_act_1947.pdf",
    "maternity_benefit_act_1961.pdf": "maternity_act_1961.pdf",
    "minimum_wages_act_1948.pdf":    "minimum_wages_1948.pdf",
    "employees_comp_act_1923.pdf":   None,   # NOT in corpus
    "water_act_1974.pdf":            "the_water_(prevention_and_control_of_pollution)_act,_1974.pdf",
    "wildlife_protection_act_1972.pdf": "wildlife_protection_1972.pdf",
    "epa_1986.pdf":                  "the_environment_protection_act,1986.pdf",
    "trademark_act_1999.pdf":        "the_trade_marks_act,_1999.pdf",
    "consumer_protection_act_2019.pdf": "consumer_pro_Act_2019.pdf",
    "ni_act_1881.pdf":               "negotiable_instruments_act,_1881.pdf",
    "benami_trans_act_2016.pdf":     "prohibition_benami_property_act_1988.pdf",
    "pmla_2002.pdf":                 "preven_moneylau_act_2002.pdf",
    "fema_1999.pdf":                 "fema_act_1999.pdf",
    "cgst_act_2017.pdf":             "central_gst_2017.pdf",
    "pca_act_1988.pdf":              "prevent_corrupt_act_1988.pdf",
    "motor_vehicles_act_1988.pdf":   "motor_vehicles_1988.pdf",
    "ibc_2016.pdf":                  "insolvency_bankruptcy_2016.pdf",
}

_ACT_CODE_MAP: dict[str, str] = {
    # Short code used in tuples → actual code stored in vectorstore
    "constitution":             "constitution",           # Constitution.pdf → stem.lower = constitution
    "pocso_act_2012":           "pocso_2012",
    "arbitration_act_1996":     "arbi_concil_act_1996",
    "evidence_act_1872":        "evidence_act_1860",
    "specific_relief_act_1963": "spl_relief_act_1963",
    "id_act_1947":              "industrial_disputes_act_1947",
    "maternity_benefit_act_1961": "maternity_act_1961",
    "minimum_wages_act_1948":   "minimum_wages_1948",
    "employees_comp_act_1923":  None,                     # NOT in corpus
    "water_act_1974":           "the_water_(prevention_and_control_of_pollution)_act,_1974",
    "wildlife_protection_act_1972": "wildlife_protection_1972",
    "epa_1986":                 "the_environment_protection_act,1986",
    "trademark_act_1999":       "the_trade_marks_act,_1999",
    "consumer_protection_act_2019": "consumer_pro_act_2019",
    "ni_act_1881":              "negotiable_instruments_act,_1881",
    "benami_trans_act_2016":    "prohibition_benami_property_act_1988",
    "pmla_2002":                "preven_moneylau_act_2002",
    "fema_1999":                "fema_act_1999",
    "cgst_act_2017":            "central_gst_2017",
    "pca_act_1988":             "prevent_corrupt_act_1988",
    "motor_vehicles_act_1988":  "motor_vehicles_1988",
    "ibc_2016":                 "insolvency_bankruptcy_2016",
}


def _resolve_act(act: str) -> str:
    """Return the canonical act code for use in expected_targets."""
    return _ACT_CODE_MAP.get(act, act)


def _resolve_doc(src_doc: str | None) -> str | None:
    """Return the canonical source_document filename."""
    if src_doc is None:
        return None
    resolved = _FILENAME_MAP.get(src_doc, src_doc)
    return resolved  # May be None for acts not in corpus


# ─── Helper: build an expected_target entry ───────────────────────────────────

def _tgt(act: str, section: str, source_doc: str | None) -> dict:
    return {
        "act":               _resolve_act(act),
        "section":           section,
        "source_document":   _resolve_doc(source_doc),
        "source_chunk_id":   None,       # populated by validate_sources.py
        "source_text_sha256": None,      # populated by validate_sources.py
    }


def _group(act: str, section: str) -> str:
    """Deterministic group_id for a single Act+Section."""
    return f"{act}__{section}"


def _group_xref(*pairs: tuple[str, str]) -> str:
    """Deterministic group_id for cross-reference queries (sorted canonical)."""
    canonical = sorted(f"{a}__{s}" for a, s in pairs)
    return "xref__" + "__".join(canonical)


def _group_noanswer(topic: str) -> str:
    return f"noanswer__{topic}"


# ─── Router prediction (DIAGNOSTIC ONLY) ────────────────────────────────────
# router_prediction is computed by calling parse_intent() on the query.
# It is NOT the ground-truth label; it is included only for disagreement analysis.

def _intent(query: str) -> str:
    """Return what the current intent router predicts for this query (diagnostic)."""
    intent, _ = parse_intent(query)
    return intent


# ─── Semantic expected intent (GOLD LABEL) ───────────────────────────────────
# expected_intent is assigned from the SEMANTIC PURPOSE of the query,
# independent of what parse_intent() would predict.
# Mapping is based on query_type (assigned intentionally per candidate).

_QTYPE_TO_INTENT: dict[str, str] = {
    "punishment":     "punishment",
    "definition":     "definition",
    "offence_scope":  "offence_scope",
    "bail":           "bail",
    "procedure":      "procedure",
    "statute_lookup": "statute_text",
    # These have no 1-to-1 match in the 10-intent taxonomy:
    "safeguard":      "rag",
    "cross_reference": "rag",
    "no_answer":      "rag",
    # general_semantic is resolved per-query below
}


def _sem_intent(query_type: str, query: str) -> str:
    """
    Semantically appropriate expected intent for a query.

    This is the gold label for intent evaluation.
    DO NOT call parse_intent() here — that would be circular labelling.

    Rules:
    - query_type → intent via _QTYPE_TO_INTENT for unambiguous cases.
    - "penalty_range" → penalty_min / penalty_max / penalty_range based on wording.
    - "general_semantic" → "definition" if query asks "what is/what are/define";
                         → "procedure" if query asks "how to/how does";
                         → "rag" otherwise.
    """
    if query_type in _QTYPE_TO_INTENT:
        return _QTYPE_TO_INTENT[query_type]

    if query_type == "penalty_range":
        q = query.lower()
        if any(w in q for w in ("minimum", "min ", "least", "lower bound")):
            return "penalty_min"
        if any(w in q for w in ("maximum", "max ", "greatest", "upper bound")):
            return "penalty_max"
        return "penalty_range"

    if query_type == "general_semantic":
        q = query.lower().strip()
        if q.startswith(("what is", "what are", "define", "who is", "what does")):
            return "definition"
        if q.startswith(("how to", "how does", "how is", "how can", "how do")):
            return "procedure"
        return "rag"

    return "rag"


# ─── LEGACY 21-query set (Phase 2A sanity-check) ─────────────────────────────

# (id, query, [(act,section)], source_doc, source_sec, query_type, domain, difficulty, answerable, notes)
_LEGACY_RAW: list[tuple] = [
    ("leg_01", "What is the punishment for murder?",
     [("ipc_1860", "302")], "ipc_1860.pdf", "302", "punishment", "criminal", "easy", True, "Legacy baseline"),
    ("leg_02", "Definition of robbery",
     [("ipc_1860", "390")], "ipc_1860.pdf", "390", "definition", "criminal", "easy", True, "Legacy baseline"),
    ("leg_03", "What constitutes extortion?",
     [("ipc_1860", "383")], "ipc_1860.pdf", "383", "offence_scope", "criminal", "easy", True, "Legacy baseline"),
    ("leg_04", "How to file an FIR?",
     [("crpc_1973", "154")], "crpc_1973.pdf", "154", "procedure", "criminal", "easy", True, "Legacy baseline"),
    ("leg_05", "Procedure for anticipatory bail",
     [("crpc_1973", "438")], "crpc_1973.pdf", "438", "bail", "criminal", "medium", True, "Legacy baseline"),
    ("leg_06", "Punishment for rape",
     [("ipc_1860", "376")], "ipc_1860.pdf", "376", "punishment", "criminal", "easy", True, "Legacy baseline"),
    ("leg_07", "What is culpable homicide?",
     [("ipc_1860", "299")], "ipc_1860.pdf", "299", "definition", "criminal", "medium", True, "Legacy baseline"),
    ("leg_08", "Rights of an arrested person",
     [("crpc_1973", "50"), ("crpc_1973", "56")], "crpc_1973.pdf", "50", "safeguard", "criminal", "medium", True, "Legacy baseline; multi-section"),
    ("leg_09", "What is the IT Act provision for hacking?",
     [("it_act_2000", "66")], "it_act_2000.pdf", "66", "statute_lookup", "information_technology", "medium", True, "Legacy baseline"),
    ("leg_10", "Right to equality under Constitution",
     [("constitution", "14")], "constitution.pdf", "14", "definition", "constitutional", "easy", True, "Legacy baseline"),
    ("leg_11", "Freedom of speech and expression",
     [("constitution", "19")], "constitution.pdf", "19", "definition", "constitutional", "easy", True, "Legacy baseline"),
    ("leg_12", "What is Section 302 IPC?",
     [("ipc_1860", "302")], "ipc_1860.pdf", "302", "statute_lookup", "criminal", "easy", True, "Legacy baseline"),
    ("leg_13", "Punishment for theft",
     [("ipc_1860", "379")], "ipc_1860.pdf", "379", "punishment", "criminal", "easy", True, "Legacy baseline"),
    ("leg_14", "Minimum punishment for rape",
     [("ipc_1860", "376")], "ipc_1860.pdf", "376", "punishment", "criminal", "medium", True, "Legacy baseline"),
    ("leg_15", "What is Section 498A of IPC?",
     [("ipc_1860", "498A")], "ipc_1860.pdf", "498A", "statute_lookup", "criminal", "easy", True, "Legacy baseline"),
    ("leg_16", "Punishment for dowry death",
     [("ipc_1860", "304B")], "ipc_1860.pdf", "304B", "punishment", "criminal", "easy", True, "Legacy baseline"),
    ("leg_17", "What is bail?",
     [("crpc_1973", "436")], "crpc_1973.pdf", "436", "definition", "criminal", "easy", True, "Legacy baseline"),
    ("leg_18", "Corporate fraud punishment under Companies Act",
     [("companies_act_2013", "447")], "companies_act_2013.pdf", "447", "punishment", "corporate", "medium", True, "Legacy baseline"),
    ("leg_19", "Environmental protection laws in India",
     [("epa_1986", "3")], "epa_1986.pdf", "3", "general_semantic", "environment", "hard", True, "Legacy baseline; broad query"),
    ("leg_20", "What is the Consumer Protection Act about?",
     [("consumer_protection_act_2019", "2")], "consumer_protection_act_2019.pdf", "2", "general_semantic", "consumer", "hard", True, "Legacy baseline; broad query"),
    ("leg_21", "How is a company incorporated?",
     [("companies_act_2013", "7")], "companies_act_2013.pdf", "7", "procedure", "corporate", "hard", True, "Legacy baseline"),
]

_INTENT_TO_QTYPE = {
    "punishment":    "punishment",
    "penalty_min":   "penalty_range",
    "penalty_max":   "penalty_range",
    "penalty_range": "penalty_range",
    "definition":    "definition",
    "offence_scope": "offence_scope",
    "statute_text":  "statute_lookup",
    "procedure":     "procedure",
    "bail":          "bail",
    "rag":           "general_semantic",
}


def _build_legacy() -> list[dict]:
    records = []
    for row in _LEGACY_RAW:
        (lid, query, pairs, src_doc, src_sec,
         qtype, domain, diff, answerable, notes) = row
        targets     = [_tgt(act, sec, src_doc) for (act, sec) in pairs]
        sem_intent  = _sem_intent(qtype, query)   # semantic gold label
        router_pred = _intent(query)               # diagnostic: router output
        # group: first target's pair
        primary = pairs[0]
        group   = _group(primary[0], primary[1]) if answerable else _group_noanswer(lid)
        records.append({
            "id":                  lid,
            "query":               query,
            "expected_targets":    targets,
            "task_type":           "direct",       # legacy set uses direct trigger phrasing
            "expected_intent":     sem_intent,     # GOLD LABEL (not from parse_intent)
            "router_prediction":   router_pred,    # DIAGNOSTIC
            "query_type":          qtype,
            "legal_domain":        domain,
            "difficulty":          diff,
            "answerable":          answerable,
            "group_id":            group,
            "source_document":     src_doc,
            "source_section":      src_sec,
            "source_basis":        "Phase 2A legacy baseline query",
            "split":               None,
            "provenance_status":   "incomplete",   # pending validate_sources.py
            "semantic_status":     "review_required",
            "human_review_status": "unreviewed",
            "verification_status": "candidate",
            "notes":               notes,
        })
    return records


# ─── CANDIDATE POOL ───────────────────────────────────────────────────────────
#
# Tuple format:
#   (id, query, [(act, sec), ...], task_type, query_type, domain, difficulty,
#    answerable, group_key_args, src_doc, src_sec, src_basis, notes)
#
# group_key_args: tuple passed to _group() or _group_xref() or _group_noanswer()
# For no-answer: group_key_args = ("noanswer", topic_slug)
# For cross-ref: group_key_args = ("xref", (act1,sec1), (act2,sec2), ...)
#
# All are verification_status="candidate" at build time.

_C: list[tuple] = [

    # ══════════════════════════════════════════════════════════════════════════
    # IPC 1860 — Criminal
    # ══════════════════════════════════════════════════════════════════════════

    # ── Attempt to murder (§307) ──
    ("c001", "What is the punishment for attempt to murder?",
     [("ipc_1860","307")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","307"), "ipc_1860.pdf", "307",
     "IPC §307: attempt to murder — imprisonment up to 10 years or life if hurt caused",
     "Direct trigger: 'punishment for'"),

    ("c002", "If someone tries to kill but fails what section applies",
     [("ipc_1860","307")], "indirect", "punishment", "criminal", "hard",
     True, ("ipc_1860","307"), "ipc_1860.pdf", "307",
     "IPC §307: attempt to murder — colloquial indirect",
     "Hard: indirect scenario, no legal vocabulary"),

    ("c003", "How long can someone be jailed for trying to commit murder",
     [("ipc_1860","307")], "colloquial", "punishment", "criminal", "medium",
     True, ("ipc_1860","307"), "ipc_1860.pdf", "307",
     "IPC §307: attempted murder sentence",
     "Colloquial: 'jailed for trying to commit murder'"),

    # ── Dowry death (§304B) ──
    ("c004", "What is dowry death under IPC?",
     [("ipc_1860","304B")], "paraphrase", "definition", "criminal", "easy",
     True, ("ipc_1860","304B"), "ipc_1860.pdf", "304B",
     "IPC §304B: dowry death — death within 7 years, soon before marriage by husband/relatives",
     "Paraphrase: 'What is X' routes to rag but semantically definition"),

    ("c005", "Punishment for dowry death",
     [("ipc_1860","304B")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","304B"), "ipc_1860.pdf", "304B",
     "IPC §304B: minimum 7 years, may extend to life",
     "Direct trigger"),

    ("c006", "What happens legally when a bride dies within 7 years of marriage due to burns",
     [("ipc_1860","304B")], "colloquial", "definition", "criminal", "hard",
     True, ("ipc_1860","304B"), "ipc_1860.pdf", "304B",
     "IPC §304B: dowry death — 7-year proximity",
     "Colloquial scenario without legal term"),

    # ── Cruelty by husband (§498A) ──
    ("c007", "What constitutes cruelty by husband under IPC?",
     [("ipc_1860","498A")], "direct", "offence_scope", "criminal", "easy",
     True, ("ipc_1860","498A"), "ipc_1860.pdf", "498A",
     "IPC §498A: cruelty — wilful conduct endangering wife's life/health or harassment for dowry",
     "Direct trigger: 'what constitutes'"),

    ("c008", "Punishment for harassment of wife by husband and in-laws",
     [("ipc_1860","498A")], "paraphrase", "punishment", "criminal", "medium",
     True, ("ipc_1860","498A"), "ipc_1860.pdf", "498A",
     "IPC §498A: up to 3 years imprisonment and fine",
     "Paraphrase: harassment by in-laws vs 'cruelty'"),

    # ── Criminal breach of trust (§406) ──
    ("c009", "Define criminal breach of trust",
     [("ipc_1860","405")], "paraphrase", "definition", "criminal", "easy",
     True, ("ipc_1860","405"), "ipc_1860.pdf", "405",
     "IPC §405: criminal breach of trust — dishonest misappropriation by a person entrusted",
     "Paraphrase: 'Define X' without 'of' → rag intent"),

    ("c010", "Punishment for criminal breach of trust",
     [("ipc_1860","406")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","406"), "ipc_1860.pdf", "406",
     "IPC §406: imprisonment up to 3 years or fine or both",
     "Direct trigger"),

    ("c011", "What section covers an employee misusing funds entrusted by employer",
     [("ipc_1860","405"),("ipc_1860","406")], "indirect", "offence_scope", "criminal", "hard",
     True, ("ipc_1860","405"), "ipc_1860.pdf", "405",
     "IPC §405/406: criminal breach of trust — employer entrusting employee",
     "Indirect: 'employee misusing funds' without naming CBT"),

    # ── Grievous hurt (§320/321/322) ──
    ("c012", "What is the definition of grievous hurt?",
     [("ipc_1860","320")], "direct", "definition", "criminal", "easy",
     True, ("ipc_1860","320"), "ipc_1860.pdf", "320",
     "IPC §320: 8 categories of grievous hurt",
     "Direct trigger: 'definition of'"),

    ("c013", "Punishment for causing grievous hurt",
     [("ipc_1860","325")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","325"), "ipc_1860.pdf", "325",
     "IPC §325: up to 7 years + fine",
     "Direct trigger"),

    ("c014", "Punishment for grievous hurt by dangerous weapons",
     [("ipc_1860","326")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","326"), "ipc_1860.pdf", "326",
     "IPC §326: up to 10 years or life + fine",
     "Direct trigger: more severe than §325"),

    # ── Common intention (§34) ──
    ("c015", "What is common intention under Indian criminal law?",
     [("ipc_1860","34")], "paraphrase", "definition", "criminal", "medium",
     True, ("ipc_1860","34"), "ipc_1860.pdf", "34",
     "IPC §34: acts done by several persons in furtherance of common intention",
     "Paraphrase: routes to rag intent"),

    ("c016", "If multiple people commit a crime together who is legally responsible",
     [("ipc_1860","34")], "colloquial", "offence_scope", "criminal", "hard",
     True, ("ipc_1860","34"), "ipc_1860.pdf", "34",
     "IPC §34: common intention doctrine",
     "Colloquial scenario"),

    # ── Abetment (§107-108) ──
    ("c017", "What is abetment under IPC?",
     [("ipc_1860","107")], "paraphrase", "definition", "criminal", "easy",
     True, ("ipc_1860","107"), "ipc_1860.pdf", "107",
     "IPC §107: abetment — instigating, conspiring, aiding",
     "Paraphrase: routes to rag"),

    ("c018", "Punishment for abetment of an offence",
     [("ipc_1860","109")], "direct", "punishment", "criminal", "medium",
     True, ("ipc_1860","109"), "ipc_1860.pdf", "109",
     "IPC §109: abettor punishable with the same punishment as principal",
     "Direct trigger"),

    # ── Kidnapping (§359-363) ──
    ("c019", "Definition of kidnapping under IPC",
     [("ipc_1860","359")], "direct", "definition", "criminal", "easy",
     True, ("ipc_1860","359"), "ipc_1860.pdf", "359",
     "IPC §359/360/361: kidnapping from India or from lawful guardianship",
     "Direct trigger: 'definition of'"),

    ("c020", "Punishment for kidnapping from lawful guardianship",
     [("ipc_1860","363")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","363"), "ipc_1860.pdf", "363",
     "IPC §363: up to 7 years + fine",
     "Direct trigger"),

    # ── Dacoity (§391) ──
    ("c021", "What constitutes dacoity under IPC?",
     [("ipc_1860","391")], "direct", "offence_scope", "criminal", "easy",
     True, ("ipc_1860","391"), "ipc_1860.pdf", "391",
     "IPC §391: dacoity — 5+ persons committing or attempting robbery",
     "Direct trigger: 'what constitutes'"),

    ("c022", "Punishment for dacoity",
     [("ipc_1860","395")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","395"), "ipc_1860.pdf", "395",
     "IPC §395: rigorous imprisonment for 10 years to life",
     "Direct trigger"),

    # ── Sedition (§124A) ──
    ("c023", "What is sedition under IPC?",
     [("ipc_1860","124A")], "paraphrase", "definition", "criminal", "medium",
     True, ("ipc_1860","124A"), "ipc_1860.pdf", "124A",
     "IPC §124A: exciting disaffection against the Government",
     "Paraphrase: routes to rag; note §124A challenged constitutionally"),

    # ── Wrongful confinement (§340) ──
    ("c024", "What is wrongful confinement?",
     [("ipc_1860","340")], "paraphrase", "definition", "criminal", "easy",
     True, ("ipc_1860","340"), "ipc_1860.pdf", "340",
     "IPC §340: wrongful restraint so as to prevent going beyond certain circumscribing limits",
     "Paraphrase: routes to rag"),

    ("c025", "Punishment for wrongful confinement",
     [("ipc_1860","342")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","342"), "ipc_1860.pdf", "342",
     "IPC §342: up to 1 year or fine or both",
     "Direct trigger"),

    # ── Outraging modesty (§354) ──
    ("c026", "What section covers assault with intent to outrage a woman's modesty",
     [("ipc_1860","354")], "paraphrase", "statute_lookup", "criminal", "medium",
     True, ("ipc_1860","354"), "ipc_1860.pdf", "354",
     "IPC §354: assault or criminal force to woman to outrage her modesty",
     "Paraphrase: routes to rag"),

    ("c027", "Punishment for outraging modesty of a woman",
     [("ipc_1860","354")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","354"), "ipc_1860.pdf", "354",
     "IPC §354: min 1 year, up to 5 years + fine",
     "Direct trigger"),

    # ── Stalking (BNS §78, formerly IPC §354D) ──
    # Phase 3C: IPC §354D not in indexed corpus (IPC PDF predates Criminal Law
    # Amendment Act 2013). BNS §78 (stalking) IS in indexed corpus with text.
    # Query changed from "under IPC" → "under Indian law" to match BNS target.
    ("c028", "What is stalking under Indian law?",
     [("bns_2023","78")], "paraphrase", "definition", "criminal", "easy",
     True, ("bns_2023","78"), "bns_2023.pdf", "78",
     "BNS §78 (stalking): following a woman, contacting despite disinterest, monitoring internet use. "
     "Formerly IPC §354D (Criminal Law Amendment Act 2013); IPC §354D absent from indexed corpus.",
     "Phase 3C: redirected from IPC §354D (missing) to BNS §78 (indexed, text OK)"),

    # ── Voyeurism (BNS §77, formerly IPC §354C) ──
    # Phase 3C: IPC §354C not in indexed corpus. BNS §77 (voyeurism) IS in corpus.
    ("c029", "Punishment for voyeurism under Indian law",
     [("bns_2023","77")], "direct", "punishment", "criminal", "easy",
     True, ("bns_2023","77"), "bns_2023.pdf", "77",
     "BNS §77 (voyeurism): 1–3 years (first conviction), 3–7 years (subsequent). "
     "Formerly IPC §354C; IPC §354C absent from indexed corpus.",
     "Phase 3C: redirected from IPC §354C (missing) to BNS §77 (indexed, text OK)"),

    # ── Acid attack (BNS §124, formerly IPC §326A) ──
    # Phase 3C: IPC §326A not in indexed corpus. BNS §124 IS in corpus.
    ("c030", "Punishment for acid attack",
     [("bns_2023","124")], "direct", "punishment", "criminal", "easy",
     True, ("bns_2023","124"), "bns_2023.pdf", "124",
     "BNS §124 (voluntarily causing grievous hurt by use of acid, etc.): minimum 10 years to life. "
     "Formerly IPC §326A; IPC §326A absent from indexed corpus.",
     "Phase 3C: redirected from IPC §326A (missing) to BNS §124 (indexed, text OK)"),

    # ── Unlawful assembly (§141) ──
    ("c031", "What is an unlawful assembly under IPC?",
     [("ipc_1860","141")], "paraphrase", "definition", "criminal", "easy",
     True, ("ipc_1860","141"), "ipc_1860.pdf", "141",
     "IPC §141: assembly of 5+ persons with common object to use criminal force etc.",
     "Paraphrase: routes to rag"),

    # ── Rioting (§146/147) ──
    ("c032", "Punishment for rioting",
     [("ipc_1860","147")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","147"), "ipc_1860.pdf", "147",
     "IPC §147: up to 2 years or fine or both",
     "Direct trigger"),

    # ── Culpable homicide (§299/304) ──
    ("c033", "What is the punishment for culpable homicide not amounting to murder?",
     [("ipc_1860","304")], "direct", "punishment", "criminal", "medium",
     True, ("ipc_1860","304"), "ipc_1860.pdf", "304",
     "IPC §304: up to 10 years or life depending on intent/knowledge",
     "Direct trigger; requires distinguishing from §302"),

    ("c034", "Difference between murder and culpable homicide not amounting to murder",
     [("ipc_1860","299"),("ipc_1860","300")], "cross_reference", "cross_reference", "criminal", "hard",
     True, ("ipc_1860","299"), "ipc_1860.pdf", "299",
     "IPC §299 vs §300: culpable homicide vs murder — degree of intention",
     "Cross-reference: requires comparing two sections"),

    # ── Cheating (§415/420) ──
    ("c035", "Define cheating under IPC",
     [("ipc_1860","415")], "paraphrase", "definition", "criminal", "easy",
     True, ("ipc_1860","415"), "ipc_1860.pdf", "415",
     "IPC §415: cheating — deceiving any person, inducing them to deliver property",
     "Paraphrase: 'Define X' without 'of' routes to rag"),

    ("c036", "What makes cheating a criminal offence with imprisonment up to 7 years",
     [("ipc_1860","420")], "indirect", "offence_scope", "criminal", "hard",
     True, ("ipc_1860","420"), "ipc_1860.pdf", "420",
     "IPC §420: cheating and dishonestly inducing delivery of property — 7-year limit",
     "Indirect: '7 years' hints at specific aggravated form"),

    # ─── IPC additional ───────────────────────────────────────────────────────

    # ── Theft (§378/379) ──
    ("c037", "Punishment for theft",
     [("ipc_1860","379")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","379"), "ipc_1860.pdf", "379",
     "IPC §379: up to 3 years or fine or both",
     "Direct trigger"),

    ("c038", "How long can someone be imprisoned for stealing property",
     [("ipc_1860","379")], "colloquial", "punishment", "criminal", "medium",
     True, ("ipc_1860","379"), "ipc_1860.pdf", "379",
     "IPC §379: stealing → up to 3 years",
     "Colloquial: 'stealing' not legal term 'theft'"),

    ("c039", "What sentence can a pickpocket receive under Indian law",
     [("ipc_1860","379")], "colloquial", "punishment", "criminal", "hard",
     True, ("ipc_1860","379"), "ipc_1860.pdf", "379",
     "IPC §379: pickpocketing is theft, up to 3 years",
     "Colloquial: 'pickpocket' not in IPC text"),

    # ── Robbery (§390/392) ──
    ("c040", "Definition of robbery under IPC",
     [("ipc_1860","390")], "direct", "definition", "criminal", "easy",
     True, ("ipc_1860","390"), "ipc_1860.pdf", "390",
     "IPC §390: robbery — theft or extortion combined with hurt/force/fear",
     "Direct trigger: 'definition of'"),

    ("c041", "Punishment for robbery",
     [("ipc_1860","392")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","392"), "ipc_1860.pdf", "392",
     "IPC §392: up to 10 years + fine; 14 years on highway at night",
     "Direct trigger"),

    # ── Murder (§300/302) ──
    ("c042", "Punishment for murder",
     [("ipc_1860","302")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","302"), "ipc_1860.pdf", "302",
     "IPC §302: death or imprisonment for life, and fine",
     "Direct trigger"),

    ("c043", "Under what circumstances does homicide become murder",
     [("ipc_1860","300")], "indirect", "offence_scope", "criminal", "hard",
     True, ("ipc_1860","300"), "ipc_1860.pdf", "300",
     "IPC §300: four clauses converting culpable homicide to murder",
     "Indirect: 'circumstances' without naming §300"),

    # ── Rape (§375/376) ──
    ("c044", "Punishment for rape",
     [("ipc_1860","376")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","376"), "ipc_1860.pdf", "376",
     "IPC §376: minimum 10 years, may extend to life + fine",
     "Direct trigger"),

    ("c045", "What is the minimum sentence for a sexual offence against a woman under IPC",
     [("ipc_1860","376")], "paraphrase", "penalty_range", "criminal", "medium",
     True, ("ipc_1860","376"), "ipc_1860.pdf", "376",
     "IPC §376: min 10 years rigorous imprisonment",
     "Paraphrase: 'sexual offence' not 'rape'; routes to rag"),

    # ── Gang rape (§376D) ──
    ("c046", "Punishment for gang rape in India",
     [("ipc_1860","376D")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","376D"), "ipc_1860.pdf", "376D",
     "IPC §376D: 20 years to life",
     "Direct trigger"),

    # ── Defamation (§499/500) ──
    ("c047", "What is defamation under Indian law?",
     [("ipc_1860","499")], "paraphrase", "definition", "criminal", "easy",
     True, ("ipc_1860","499"), "ipc_1860.pdf", "499",
     "IPC §499: imputation to harm reputation by words/signs/visible representations",
     "Paraphrase: routes to rag"),

    ("c048", "Punishement for defamation under IPC",
     [("ipc_1860","500")], "typo", "punishment", "criminal", "medium",
     True, ("ipc_1860","500"), "ipc_1860.pdf", "500",
     "IPC §500: simple imprisonment up to 2 years or fine or both",
     "Typo: 'Punishement' — misspelling causes rag routing"),

    # ── Extortion (§383/384) ──
    ("c049", "What is extortion under IPC?",
     [("ipc_1860","383")], "paraphrase", "definition", "criminal", "easy",
     True, ("ipc_1860","383"), "ipc_1860.pdf", "383",
     "IPC §383: extortion — putting in fear to deliver property",
     "Paraphrase: routes to rag"),

    ("c050", "Punishment for extortion",
     [("ipc_1860","384")], "direct", "punishment", "criminal", "easy",
     True, ("ipc_1860","384"), "ipc_1860.pdf", "384",
     "IPC §384: up to 3 years or fine or both",
     "Direct trigger"),

    # ─── CrPC 1973 ────────────────────────────────────────────────────────────

    # ── FIR (§154) ──
    ("c051", "How to file an FIR for a cognizable offence",
     [("crpc_1973","154")], "direct", "procedure", "criminal", "easy",
     True, ("crpc_1973","154"), "crpc_1973.pdf", "154",
     "CrPC §154: FIR — information in cognizable offence, written, signed",
     "Direct trigger: 'How to'"),

    ("c052", "What happens if police refuse to register an FIR",
     [("crpc_1973","154")], "indirect", "procedure", "criminal", "hard",
     True, ("crpc_1973","154"), "crpc_1973.pdf", "154",
     "CrPC §154(3): complainant may send substance to Superintendent of Police",
     "Indirect: 'refuse to register' → §154(3) sub-provision"),

    ("c053", "When can police arrest a person without a warrant?",
     [("crpc_1973","41")], "paraphrase", "procedure", "criminal", "medium",
     True, ("crpc_1973","41"), "crpc_1973.pdf", "41",
     "CrPC §41: conditions for warrantless arrest — cognisable offence etc.",
     "Paraphrase: routes to rag"),

    ("c054", "What rights does an arrested person have",
     [("crpc_1973","50"),("crpc_1973","56")], "paraphrase", "safeguard", "criminal", "medium",
     True, ("crpc_1973","50"), "crpc_1973.pdf", "50",
     "CrPC §50: person arrested to be informed of grounds; §56: right to counsel",
     "Paraphrase: routes to rag; multiple sections"),

    # ── Bail (§436/437/438/439) ──
    ("c055", "What is anticipatory bail?",
     [("crpc_1973","438")], "paraphrase", "bail", "criminal", "easy",
     True, ("crpc_1973","438"), "crpc_1973.pdf", "438",
     "CrPC §438: direction for bail to person apprehending arrest",
     "Paraphrase: bail keyword → bail intent"),

    ("c056", "How to apply for anticipatory bail in India",
     [("crpc_1973","438")], "direct", "bail", "criminal", "easy",
     True, ("crpc_1973","438"), "crpc_1973.pdf", "438",
     "CrPC §438: application to Sessions Court or High Court",
     "Direct trigger: 'How to' + bail → bail intent"),

    ("c057", "Can anticipatory bail be cancelled?",
     [("crpc_1973","438")], "paraphrase", "bail", "criminal", "medium",
     True, ("crpc_1973","438"), "crpc_1973.pdf", "438",
     "CrPC §438(2): court may impose conditions; cancellation under §439(2)",
     "Paraphrase: bail keyword"),

    ("c058", "When must bail be granted for a bailable offence",
     [("crpc_1973","436")], "paraphrase", "bail", "criminal", "easy",
     True, ("crpc_1973","436"), "crpc_1973.pdf", "436",
     "CrPC §436: mandatory bail for bailable offences",
     "Paraphrase: bail keyword; routes to bail intent"),

    ("c059", "What is the right to bail if police fail to complete investigation within time",
     [("crpc_1973","167")], "indirect", "bail", "criminal", "hard",
     True, ("crpc_1973","167"), "crpc_1973.pdf", "167",
     "CrPC §167(2): default bail (NDOH) if charge-sheet not filed in 60/90 days",
     "Indirect: 'police fail to complete investigation' → default bail concept"),

    ("c060", "What are the special powers of High Court regarding bail",
     [("crpc_1973","439")], "paraphrase", "bail", "criminal", "medium",
     True, ("crpc_1973","439"), "crpc_1973.pdf", "439",
     "CrPC §439: special powers of High Court and Court of Sessions",
     "Paraphrase: bail keyword"),

    # ── Investigation / charge sheet ──
    ("c061", "When must police file a charge sheet after arresting someone",
     [("crpc_1973","173")], "indirect", "procedure", "criminal", "medium",
     True, ("crpc_1973","173"), "crpc_1973.pdf", "173",
     "CrPC §173: police report (charge sheet) — conclusion of investigation",
     "Indirect: routes to rag"),

    ("c062", "Can the High Court quash an FIR under its inherent powers",
     [("crpc_1973","482")], "indirect", "procedure", "criminal", "hard",
     True, ("crpc_1973","482"), "crpc_1973.pdf", "482",
     "CrPC §482: inherent powers of High Court to make orders to prevent abuse",
     "Indirect: scenario-based"),

    # ─── BNS 2023 ─────────────────────────────────────────────────────────────

    ("c063", "Punishment for murder under Bharatiya Nyaya Sanhita 2023",
     [("bns_2023","101")], "direct", "punishment", "criminal", "easy",
     True, ("bns_2023","101"), "bns_2023.pdf", "101",
     "BNS §101: murder — death or imprisonment for life + fine",
     "Direct trigger; BNS replaces IPC from July 2024"),

    ("c064", "What is the equivalent of IPC Section 302 in BNS?",
     [("ipc_1860","302"),("bns_2023","101")], "cross_reference", "cross_reference", "criminal", "hard",
     True, ("ipc_1860","302"), "bns_2023.pdf", "101",
     "BNS §101 ≈ IPC §302 for murder",
     "Cross-reference: IPC vs BNS equivalence"),

    ("c065", "Punishment for rape under Bharatiya Nyaya Sanhita",
     [("bns_2023","63")], "direct", "punishment", "criminal", "easy",
     True, ("bns_2023","63"), "bns_2023.pdf", "63",
     "BNS §63: rape — min 10 years rigorous imprisonment",
     "Direct trigger"),

    ("c066", "How does BNS 2023 define organised crime?",
     [("bns_2023","111")], "paraphrase", "definition", "criminal", "medium",
     True, ("bns_2023","111"), "bns_2023.pdf", "111",
     "BNS §111: organised crime — continuing unlawful activity by a syndicate",
     "Paraphrase: routes to rag"),

    ("c067", "Punishment for robbery under BNS 2023",
     [("bns_2023","309")], "direct", "punishment", "criminal", "easy",
     True, ("bns_2023","309"), "bns_2023.pdf", "309",
     "BNS §309: robbery — rigorous imprisonment up to 10 years + fine",
     "Direct trigger"),

    ("c068", "What is petty organised crime under BNS?",
     [("bns_2023","112")], "paraphrase", "definition", "criminal", "medium",
     True, ("bns_2023","112"), "bns_2023.pdf", "112",
     "BNS §112: vehicle theft, snatching, cheating etc. by organised group",
     "Paraphrase: new BNS concept with no IPC equivalent"),

    # ─── POCSO Act 2012 ───────────────────────────────────────────────────────

    ("c069", "What is penetrative sexual assault under POCSO Act?",
     [("pocso_act_2012","3")], "paraphrase", "definition", "criminal", "easy",
     True, ("pocso_act_2012","3"), "pocso_act_2012.pdf", "3",
     "POCSO §3: penetrative sexual assault — defined acts against child",
     "Paraphrase: routes to rag"),

    ("c070", "Punishment for sexual assault of a child under POCSO",
     [("pocso_act_2012","6")], "direct", "punishment", "criminal", "easy",
     True, ("pocso_act_2012","6"), "pocso_act_2012.pdf", "6",
     "POCSO §6: aggravated penetrative sexual assault — min 20 years to life",
     "Direct trigger"),

    ("c071", "What protections does POCSO provide for child witnesses during trial",
     [("pocso_act_2012","35"),("pocso_act_2012","36")], "paraphrase", "safeguard", "criminal", "medium",
     True, ("pocso_act_2012","35"), "pocso_act_2012.pdf", "35",
     "POCSO §35/36: child-friendly trial procedures, camera evidence",
     "Paraphrase: routes to rag"),

    ("c072", "What is the age of a child under POCSO?",
     [("pocso_act_2012","2")], "paraphrase", "definition", "criminal", "easy",
     True, ("pocso_act_2012","2"), "pocso_act_2012.pdf", "2",
     "POCSO §2(d): child — any person below 18 years",
     "Paraphrase: definitional boundary"),

    # ─── NDPS Act 1985 ────────────────────────────────────────────────────────

    ("c073", "What is the punishment for possession of drugs for personal consumption",
     [("ndps_act_1985","27")], "paraphrase", "punishment", "criminal", "medium",
     True, ("ndps_act_1985","27"), "ndps_act_1985.pdf", "27",
     "NDPS §27: punishment for consumption of narcotic drugs — 1 year or fine",
     "Paraphrase: 'personal consumption' vs 'consumption'"),

    ("c074", "Punishment for drug trafficking under NDPS Act",
     [("ndps_act_1985","20"),("ndps_act_1985","21")], "paraphrase", "punishment", "criminal", "medium",
     True, ("ndps_act_1985","20"), "ndps_act_1985.pdf", "20",
     "NDPS §20/21: 10 years to life for commercial quantity",
     "Paraphrase: 'drug trafficking' not exact NDPS phrasing"),

    # ─── SC/ST Act ────────────────────────────────────────────────────────────

    ("c075", "What are offences under the SC/ST Prevention of Atrocities Act?",
     [("sc_st_act_1989","3")], "paraphrase", "offence_scope", "criminal", "medium",
     True, ("sc_st_act_1989","3"), "sc_st_act_1989.pdf", "3",
     "SC/ST Act §3: enumerated atrocity offences against SC/ST members",
     "Paraphrase: routes to rag"),

    # ── Hard IPC paraphrases (leakage-reduced) ─────────────────────────────
    ("c076", "What criminal liability attaches when a person abets someone who then commits suicide",
     [("ipc_1860","306")], "indirect", "punishment", "criminal", "hard",
     True, ("ipc_1860","306"), "ipc_1860.pdf", "306",
     "IPC §306: abetment of suicide — up to 10 years + fine",
     "Indirect: 'abets someone who commits suicide' without naming offence"),

    ("c077", "What sentence can a person receive for making a false accusation to police",
     [("ipc_1860","211")], "indirect", "punishment", "criminal", "hard",
     True, ("ipc_1860","211"), "ipc_1860.pdf", "211",
     "IPC §211: false charge of offence, 2–7 years",
     "Colloquial/indirect: 'false accusation' → IPC §211"),

    ("c078", "Can an employer withhold wages as a criminal matter",
     [("ipc_1860","403")], "indirect", "offence_scope", "criminal", "hard",
     True, ("ipc_1860","403"), "ipc_1860.pdf", "403",
     "IPC §403: dishonest misappropriation of property — may apply to wages",
     "Indirect/ambiguous — also covered by labour statute"),

    # ══════════════════════════════════════════════════════════════════════════
    # Constitution of India
    # ══════════════════════════════════════════════════════════════════════════

    ("c079", "What is the right to life and personal liberty under the Constitution?",
     [("constitution","21")], "paraphrase", "definition", "constitutional", "easy",
     True, ("constitution","21"), "constitution.pdf", "21",
     "Article 21: protection of life and personal liberty — no deprivation except by law",
     "Paraphrase: routes to rag"),

    ("c080", "Can the right to life under Article 21 be suspended during emergency?",
     [("constitution","21"),("constitution","359")], "cross_reference", "cross_reference", "constitutional", "hard",
     True, ("constitution","21"), "constitution.pdf", "21",
     "Article 21 vs Article 359: Art 21 NOT suspended during emergency (44th Amendment)",
     "Cross-reference: constitutional interplay"),

    ("c081", "Right to constitutional remedies under the Constitution",
     [("constitution","32")], "paraphrase", "definition", "constitutional", "easy",
     True, ("constitution","32"), "constitution.pdf", "32",
     "Article 32: right to move Supreme Court for enforcement of fundamental rights",
     "Paraphrase: routes to rag"),

    ("c082", "What writs can the Supreme Court issue to enforce fundamental rights?",
     [("constitution","32")], "paraphrase", "statute_lookup", "constitutional", "medium",
     True, ("constitution","32"), "constitution.pdf", "32",
     "Article 32(2): writs of habeas corpus, mandamus, prohibition, quo warranto, certiorari",
     "Paraphrase: 'writs the SC can issue'"),

    ("c083", "Power of High Court to issue writs",
     [("constitution","226")], "paraphrase", "statute_lookup", "constitutional", "medium",
     True, ("constitution","226"), "constitution.pdf", "226",
     "Article 226: HC writ jurisdiction — broader than SC, not limited to fundamental rights",
     "Paraphrase: routes to rag"),

    ("c084", "What does the right to equality mean under the Constitution?",
     [("constitution","14")], "paraphrase", "definition", "constitutional", "easy",
     True, ("constitution","14"), "constitution.pdf", "14",
     "Article 14: equality before law and equal protection of law",
     "Paraphrase: routes to rag"),

    ("c085", "Can fundamental rights be waived by a citizen?",
     [("constitution","13")], "indirect", "general_semantic", "constitutional", "hard",
     True, ("constitution","13"), "constitution.pdf", "13",
     "Article 13: laws inconsistent with fundamental rights void — waiver doctrine uncertain",
     "Indirect: waiver not addressed explicitly in Art 13; hard question"),

    ("c086", "Right against detention without trial under the Constitution",
     [("constitution","22")], "paraphrase", "safeguard", "constitutional", "medium",
     True, ("constitution","22"), "constitution.pdf", "22",
     "Article 22: protection against arbitrary arrest — informed of grounds, right to counsel",
     "Paraphrase: routes to rag"),

    ("c087", "Procedure for amendment of the Indian Constitution",
     [("constitution","368")], "direct", "procedure", "constitutional", "medium",
     True, ("constitution","368"), "constitution.pdf", "368",
     "Article 368: Parliament's power and procedure to amend the Constitution",
     "Direct trigger: 'Procedure for'"),

    ("c088", "What are the fundamental duties of citizens under the Constitution?",
     [("constitution","51A")], "paraphrase", "general_semantic", "constitutional", "medium",
     True, ("constitution","51A"), "constitution.pdf", "51A",
     "Article 51A: eleven fundamental duties added by 42nd and 86th Amendments",
     "Paraphrase: routes to rag"),

    ("c089", "Right against self-incrimination under the Constitution",
     [("constitution","20")], "paraphrase", "safeguard", "constitutional", "medium",
     True, ("constitution","20"), "constitution.pdf", "20",
     "Article 20(3): no person accused of offence compelled to be a witness against himself",
     "Paraphrase: routes to rag"),

    ("c090", "Protection against double jeopardy under the Constitution",
     [("constitution","20")], "paraphrase", "safeguard", "constitutional", "medium",
     True, ("constitution","20"), "constitution.pdf", "20",
     "Article 20(2): no person prosecuted and punished for same offence more than once",
     "Paraphrase: routes to rag; same section as Art 20(3) — different sub-clause"),

    ("c091", "Right to free education under the Constitution",
     [("constitution","21A")], "paraphrase", "definition", "constitutional", "easy",
     True, ("constitution","21A"), "constitution.pdf", "21A",
     "Article 21A: free and compulsory education for children 6–14 years (86th Amendment)",
     "Paraphrase: routes to rag"),

    ("c092", "Can freedom of speech be restricted by law?",
     [("constitution","19")], "indirect", "general_semantic", "constitutional", "medium",
     True, ("constitution","19"), "constitution.pdf", "19",
     "Article 19(2): reasonable restrictions on speech — sovereignty, security, morality, contempt",
     "Indirect: 'can speech be restricted' → Article 19(2)"),

    ("c093", "Right to property as a constitutional right",
     [("constitution","300A")], "paraphrase", "definition", "constitutional", "medium",
     True, ("constitution","300A"), "constitution.pdf", "300A",
     "Article 300A: no person deprived of property save by authority of law",
     "Paraphrase: routes to rag; Art 300A not a fundamental right"),

    ("c094", "Who can invoke the right to constitutional remedies under Article 32",
     [("constitution","32")], "paraphrase", "general_semantic", "constitutional", "medium",
     True, ("constitution","32"), "constitution.pdf", "32",
     "Article 32: every person — not just citizens — whose fundamental right is violated",
     "Paraphrase: routes to rag"),

    # ══════════════════════════════════════════════════════════════════════════
    # Information Technology Act 2000
    # ══════════════════════════════════════════════════════════════════════════

    ("c095", "Punishment for hacking under the IT Act",
     [("it_act_2000","66")], "direct", "punishment", "information_technology", "easy",
     True, ("it_act_2000","66"), "it_act_2000.pdf", "66",
     "IT Act §66: computer related offences — up to 3 years or Rs 5 lakh or both",
     "Direct trigger"),

    ("c096", "Define unauthorised access to computer systems under Indian law",
     [("it_act_2000","43"),("it_act_2000","66")], "paraphrase", "definition", "information_technology", "medium",
     True, ("it_act_2000","43"), "it_act_2000.pdf", "43",
     "IT Act §43: penalty for damage to computer — §66 for criminal version",
     "Paraphrase: 'unauthorised access' → §43 (civil) or §66 (criminal)"),

    ("c097", "Punishment for publishing obscene material online",
     [("it_act_2000","67")], "direct", "punishment", "information_technology", "easy",
     True, ("it_act_2000","67"), "it_act_2000.pdf", "67",
     "IT Act §67: obscene material in electronic form — up to 3 years + fine",
     "Direct trigger"),

    ("c098", "What is identity theft under the IT Act?",
     [("it_act_2000","66C")], "paraphrase", "definition", "information_technology", "easy",
     True, ("it_act_2000","66C"), "it_act_2000.pdf", "66C",
     "IT Act §66C: punishment for identity theft — up to 3 years + fine",
     "Paraphrase: routes to rag"),

    # Phase 3C: removed IPC §354D from targets (not in indexed corpus).
    # Online harassment now points to IT Act §66A (void but indexed) + BNS §78 (stalking, indexed).
    ("c099", "Punishment for cyber stalking or online harassment of women",
     [("it_act_2000","66A"),("bns_2023","78")], "paraphrase", "punishment", "information_technology", "medium",
     True, ("it_act_2000","66A"), "it_act_2000.pdf", "66A",
     "IT Act §66A (void, indexed): electronic communication causing annoyance etc. "
     "BNS §78 (stalking, indexed): monitoring internet/electronic communication. "
     "§66A was struck down in Shreya Singhal (2015).",
     "Phase 3C: replaced IPC §354D (missing) with BNS §78 as second target; §66A remains as legacy reference"),

    ("c100", "What is breach of confidentiality under the IT Act?",
     [("it_act_2000","72")], "paraphrase", "definition", "information_technology", "medium",
     True, ("it_act_2000","72"), "it_act_2000.pdf", "72",
     "IT Act §72: breach of confidentiality and privacy — disclosure by intermediary",
     "Paraphrase: routes to rag"),

    ("c101", "Punishment for sending offensive messages through electronic communication",
     [("it_act_2000","66A")], "direct", "punishment", "information_technology", "hard",
     True, ("it_act_2000","66A"), "it_act_2000.pdf", "66A",
     "IT Act §66A struck down by SC in Shreya Singhal 2015 — void provision",
     "Direct trigger but provision is void; hard/challenge candidate"),

    ("c102", "Who is a certifying authority under the Information Technology Act?",
     [("it_act_2000","24")], "paraphrase", "definition", "information_technology", "medium",
     True, ("it_act_2000","24"), "it_act_2000.pdf", "24",
     "IT Act §24: certifying authority — granted licence by Controller",
     "Paraphrase: routes to rag"),

    # ══════════════════════════════════════════════════════════════════════════
    # Companies Act 2013 / Corporate
    # ══════════════════════════════════════════════════════════════════════════

    ("c103", "What are the duties of directors under the Companies Act 2013?",
     [("companies_act_2013","166")], "paraphrase", "general_semantic", "corporate", "medium",
     True, ("companies_act_2013","166"), "companies_act_2013.pdf", "166",
     "Companies Act §166: duties of directors — good faith, best interests, conflict avoidance",
     "Paraphrase: routes to rag"),

    ("c104", "Who can be appointed as director of a company under Companies Act",
     [("companies_act_2013","149")], "paraphrase", "definition", "corporate", "medium",
     True, ("companies_act_2013","149"), "companies_act_2013.pdf", "149",
     "Companies Act §149: board of directors — qualifications, minimum age, DIN",
     "Paraphrase: routes to rag"),

    ("c105", "Punishment for fraud under Companies Act 2013",
     [("companies_act_2013","447")], "direct", "punishment", "corporate", "medium",
     True, ("companies_act_2013","447"), "companies_act_2013.pdf", "447",
     "Companies Act §447: fraud — min 6 months to 10 years + fine",
     "Direct trigger"),

    ("c106", "What is a One Person Company under Indian law?",
     [("companies_act_2013","2")], "paraphrase", "definition", "corporate", "easy",
     True, ("companies_act_2013","2"), "companies_act_2013.pdf", "2",
     "Companies Act §2(62): OPC — company with only one member",
     "Paraphrase: routes to rag"),

    ("c107", "Grounds for winding up a company in India",
     [("companies_act_2013","271")], "paraphrase", "procedure", "corporate", "medium",
     True, ("companies_act_2013","271"), "companies_act_2013.pdf", "271",
     "Companies Act §271: circumstances in which company may be wound up by tribunal",
     "Paraphrase: routes to rag"),

    ("c108", "Who can initiate corporate insolvency resolution process",
     [("ibc_2016","7"),("ibc_2016","9")], "paraphrase", "procedure", "corporate", "medium",
     True, ("ibc_2016","7"), "ibc_2016.pdf", "7",
     "IBC §7: financial creditor; §9: operational creditor initiating CIRP",
     "Paraphrase: routes to rag"),

    ("c109", "What is corporate social responsibility under Companies Act?",
     [("companies_act_2013","135")], "paraphrase", "definition", "corporate", "easy",
     True, ("companies_act_2013","135"), "companies_act_2013.pdf", "135",
     "Companies Act §135: CSR — net worth Rs 500 crore or turnover Rs 1000 crore",
     "Paraphrase: routes to rag"),

    ("c110", "Powers of the Competition Commission to investigate anti-competitive agreements",
     [("competition_act_2002","19"),("competition_act_2002","26")], "paraphrase", "procedure", "corporate", "hard",
     True, ("competition_act_2002","19"), "competition_act_2002.pdf", "19",
     "Competition Act §19: inquiry into agreements; §26: investigation by DG",
     "Paraphrase: routes to rag; multiple sections"),

    ("c111", "What are shareholders rights at company annual general meeting",
     [("companies_act_2013","101"),("companies_act_2013","102")], "paraphrase", "general_semantic", "corporate", "medium",
     True, ("companies_act_2013","101"), "companies_act_2013.pdf", "101",
     "Companies Act §101: notice of AGM; §102: explanatory statement",
     "Paraphrase: routes to rag"),

    ("c112", "Penalty for failing to file annual return under Companies Act",
     [("companies_act_2013","92")], "paraphrase", "punishment", "corporate", "medium",
     True, ("companies_act_2013","92"), "companies_act_2013.pdf", "92",
     "Companies Act §92: annual return; default penalties under §99",
     "Paraphrase: routes to rag"),

    # ══════════════════════════════════════════════════════════════════════════
    # Civil Procedural — CPC, Evidence, Limitation, Arbitration, Specific Relief
    # ══════════════════════════════════════════════════════════════════════════

    ("c113", "What is a decree under the Code of Civil Procedure?",
     [("cpc_1908","2")], "paraphrase", "definition", "civil_procedural", "easy",
     True, ("cpc_1908","2"), "cpc_1908.pdf", "2",
     "CPC §2(2): decree — formal expression of adjudication conclusively determining rights",
     "Paraphrase: routes to rag"),

    ("c114", "What is the rule about burden of proof in Indian law?",
     [("evidence_act_1872","101"),("evidence_act_1872","102")], "paraphrase", "general_semantic", "civil_procedural", "medium",
     True, ("evidence_act_1872","101"), "evidence_act_1872.pdf", "101",
     "Evidence Act §101/102: burden on who asserts fact; burden of proof generally",
     "Paraphrase: routes to rag"),

    ("c115", "When is a confession made to police admissible as evidence?",
     [("evidence_act_1872","25"),("evidence_act_1872","26")], "paraphrase", "general_semantic", "civil_procedural", "medium",
     True, ("evidence_act_1872","25"), "evidence_act_1872.pdf", "25",
     "Evidence Act §25: confession to police not proved; §26: in custody also inadmissible",
     "Paraphrase: routes to rag"),

    ("c116", "What is hearsay evidence and is it admissible in India?",
     [("evidence_act_1872","60")], "paraphrase", "definition", "civil_procedural", "medium",
     True, ("evidence_act_1872","60"), "evidence_act_1872.pdf", "60",
     "Evidence Act §60: oral evidence must be direct; hearsay not addressed explicitly",
     "Paraphrase: routes to rag; legal gap — no explicit hearsay rule"),

    ("c117", "When is secondary evidence admissible under the Evidence Act?",
     [("evidence_act_1872","63"),("evidence_act_1872","65")], "paraphrase", "general_semantic", "civil_procedural", "medium",
     True, ("evidence_act_1872","63"), "evidence_act_1872.pdf", "63",
     "Evidence Act §63: secondary evidence defined; §65: when secondary evidence may be given",
     "Paraphrase: routes to rag"),

    ("c118", "What is the time limit to file a civil suit for breach of contract in India",
     [("limitation_act_1963","3"),("limitation_act_1963","55")], "paraphrase", "procedure", "civil_procedural", "medium",
     True, ("limitation_act_1963","3"), "limitation_act_1963.pdf", "3",
     "Limitation Act §3: suit filed after limitation period dismissed; Art 55: 3 years for contract",
     "Paraphrase: routes to rag"),

    ("c119", "Grounds to set aside an arbitral award in India",
     [("arbitration_act_1996","34")], "paraphrase", "procedure", "civil_procedural", "medium",
     True, ("arbitration_act_1996","34"), "arbitration_act_1996.pdf", "34",
     "Arb Act §34: grounds — incapacity, invalidity, no notice, public policy, arbitrability",
     "Paraphrase: routes to rag"),

    ("c120", "How is a foreign arbitral award enforced in India?",
     [("arbitration_act_1996","48")], "direct", "procedure", "civil_procedural", "medium",
     True, ("arbitration_act_1996","48"), "arbitration_act_1996.pdf", "48",
     "Arb Act §48: conditions for enforcement of New York Convention award",
     "Paraphrase: routes to rag"),

    ("c121", "What is the definition of a contract under Indian contract law?",
     [("contract_act_1872","2")], "direct", "definition", "civil_procedural", "easy",
     True, ("contract_act_1872","2"), "contract_act_1872.pdf", "2",
     "Contract Act §2(h): contract — agreement enforceable by law",
     "Direct trigger: 'definition of'"),

    ("c122", "When can a contract be specifically enforced by court?",
     [("specific_relief_act_1963","10")], "paraphrase", "procedure", "civil_procedural", "medium",
     True, ("specific_relief_act_1963","10"), "specific_relief_act_1963.pdf", "10",
     "Specific Relief Act §10: when contracts specifically enforceable",
     "Paraphrase: routes to rag"),

    ("c123", "What are the conditions for granting a temporary injunction?",
     [("specific_relief_act_1963","37"),("specific_relief_act_1963","38")], "paraphrase", "procedure", "civil_procedural", "medium",
     True, ("specific_relief_act_1963","37"), "specific_relief_act_1963.pdf", "37",
     "Specific Relief Act §37/38: temporary injunction — irreparable injury, balance of convenience",
     "Paraphrase: routes to rag"),

    ("c124", "Appeals to High Court under the Code of Civil Procedure",
     [("cpc_1908","96")], "paraphrase", "procedure", "civil_procedural", "medium",
     True, ("cpc_1908","96"), "cpc_1908.pdf", "96",
     "CPC §96: appeal from original decree — lie to High Court or appellate court",
     "Paraphrase: routes to rag"),

    # ══════════════════════════════════════════════════════════════════════════
    # Labour Law
    # ══════════════════════════════════════════════════════════════════════════

    ("c125", "What is the legal notice period for retrenching a worker?",
     [("id_act_1947","25F")], "paraphrase", "procedure", "labour", "medium",
     True, ("id_act_1947","25F"), "id_act_1947.pdf", "25F",
     "ID Act §25F: retrenchment — 1 month notice or pay in lieu; compensation at 15 days per year",
     "Paraphrase: routes to rag"),

    ("c126", "Maximum working hours per day in a factory under Indian law",
     [("factories_act_1948","51")], "paraphrase", "statute_lookup", "labour", "easy",
     True, ("factories_act_1948","51"), "factories_act_1948.pdf", "51",
     "Factories Act §51: max 48 hours per week; §54: max 9 hours per day",
     "Paraphrase: routes to rag"),

    ("c127", "What maternity leave is a woman worker entitled to in India?",
     [("maternity_benefit_act_1961","5")], "paraphrase", "general_semantic", "labour", "easy",
     True, ("maternity_benefit_act_1961","5"), "maternity_benefit_act_1961.pdf", "5",
     "Maternity Benefit Act §5: 26 weeks paid leave (2017 amendment) for first two children",
     "Paraphrase: routes to rag"),

    ("c128", "What are the provident fund contribution obligations for employers?",
     [("epf_act_1952","6")], "paraphrase", "general_semantic", "labour", "medium",
     True, ("epf_act_1952","6"), "epf_act_1952.pdf", "6",
     "EPF Act §6: 12% of wages contributed by employer and employee",
     "Paraphrase: routes to rag"),

    ("c129", "Definition of workman under the Industrial Disputes Act",
     [("id_act_1947","2")], "direct", "definition", "labour", "easy",
     True, ("id_act_1947","2"), "id_act_1947.pdf", "2",
     "ID Act §2(s): workman — any person employed in industry for manual/skilled/clerical work",
     "Direct trigger: 'definition of'"),

    ("c130", "Compensation for injury at workplace under Indian law",
     [("code_social_security_2020","57")], "paraphrase", "general_semantic", "labour", "medium",
     True, ("code_social_security_2020","57"), "code_social_security_2020.pdf", "57",
     "Code on Social Security 2020 §57: employer's liability for work injury — replaces Employees Compensation Act 1923",
     "Paraphrase: routes to rag; NOTE: Employees Compensation Act 1923 not in corpus; Code on Social Security 2020 consolidates it"),

    ("c131", "What are the annual leave entitlements for factory workers?",
     [("factories_act_1948","78"),("factories_act_1948","79")], "paraphrase", "general_semantic", "labour", "medium",
     True, ("factories_act_1948","78"), "factories_act_1948.pdf", "78",
     "Factories Act §78/79: earned leave — 1 day per 20 days worked",
     "Paraphrase: routes to rag"),

    ("c132", "What penalty can an employer face for non-payment of minimum wages?",
     [("minimum_wages_act_1948","22")], "paraphrase", "punishment", "labour", "medium",
     True, ("minimum_wages_act_1948","22"), "minimum_wages_act_1948.pdf", "22",
     "Minimum Wages Act §22: penalty for non-compliance — up to 6 months or Rs 500 or both",
     "Paraphrase: routes to rag"),

    ("c133", "Can a worker claim compensation for an occupational disease?",
     [("code_social_security_2020","57"),("code_social_security_2020","61")], "indirect", "general_semantic", "labour", "hard",
     True, ("code_social_security_2020","57"), "code_social_security_2020.pdf", "57",
     "Code on Social Security 2020 §57 + §61: occupational diseases covered under employment injury provisions",
     "Indirect: 'occupational disease' → Code on Social Security §57+§61; NOTE: original Employees Compensation Act 1923 not in corpus"),

    # ══════════════════════════════════════════════════════════════════════════
    # Environment
    # ══════════════════════════════════════════════════════════════════════════

    ("c134", "What is the jurisdiction of the National Green Tribunal?",
     [("ngt_act_2010","14")], "paraphrase", "general_semantic", "environment", "medium",
     True, ("ngt_act_2010","14"), "ngt_act_2010.pdf", "14",
     "NGT Act §14: disputes relating to environment, forests, biological diversity etc.",
     "Paraphrase: routes to rag"),

    ("c135", "Penalty for water pollution under the Water Act",
     [("water_act_1974","43")], "paraphrase", "punishment", "environment", "medium",
     True, ("water_act_1974","43"), "water_act_1974.pdf", "43",
     "Water Act §43: imprisonment 1.5–6 years + fine for polluting stream",
     "Paraphrase: routes to rag"),

    ("c136", "What activities are prohibited under the Wildlife Protection Act?",
     [("wildlife_protection_act_1972","9")], "paraphrase", "offence_scope", "environment", "medium",
     True, ("wildlife_protection_act_1972","9"), "wildlife_protection_act_1972.pdf", "9",
     "WPA §9: prohibition on hunting of Schedule I/II species without permit",
     "Paraphrase: routes to rag"),

    ("c137", "Power of the central government under the Environment Protection Act",
     [("epa_1986","3")], "paraphrase", "general_semantic", "environment", "medium",
     True, ("epa_1986","3"), "epa_1986.pdf", "3",
     "EPA §3: general powers to protect and improve environment",
     "Paraphrase: routes to rag"),

    ("c138", "Criminal penalty for violating environmental standards under EPA",
     [("epa_1986","15")], "paraphrase", "punishment", "environment", "medium",
     True, ("epa_1986","15"), "epa_1986.pdf", "15",
     "EPA §15: 5 years + fine for violation; extended if violation continues",
     "Paraphrase: routes to rag"),

    ("c139", "What is needed to get environmental clearance for a project in India",
     [("epa_1986","5")], "indirect", "procedure", "environment", "hard",
     True, ("epa_1986","5"), "epa_1986.pdf", "5",
     "EPA §5: directions to persons/authorities on discharge of functions",
     "Indirect: 'environmental clearance' concept → EPA §5 + EIA notification (statutory rules)"),

    ("c140", "Penalty for violating air pollution standards under the Air Act",
     [("air_act_1981","37")], "paraphrase", "punishment", "environment", "medium",
     True, ("air_act_1981","37"), "air_act_1981.pdf", "37",
     "Air Act §37: failure to comply with directions — 1.5–6 years + fine",
     "Paraphrase: routes to rag"),

    # ══════════════════════════════════════════════════════════════════════════
    # Intellectual Property
    # ══════════════════════════════════════════════════════════════════════════

    ("c141", "What constitutes trademark infringement under Indian law?",
     [("trademark_act_1999","29")], "paraphrase", "offence_scope", "intellectual_property", "medium",
     True, ("trademark_act_1999","29"), "trademark_act_1999.pdf", "29",
     "Trade Marks Act §29: infringement — use of identical/similar mark for identical/similar goods",
     "Paraphrase: routes to rag"),

    ("c142", "How long does patent protection last in India?",
     [("patents_act_1970","53")], "indirect", "general_semantic", "intellectual_property", "easy",
     True, ("patents_act_1970","53"), "patents_act_1970.pdf", "53",
     "Patents Act §53: term of patent — 20 years from date of filing",
     "Indirect: 'how long does protection last' → patent term"),

    ("c143", "What is the fair use exception in copyright law in India?",
     [("copyright_act_1957","52")], "paraphrase", "general_semantic", "intellectual_property", "medium",
     True, ("copyright_act_1957","52"), "copyright_act_1957.pdf", "52",
     "Copyright Act §52: certain acts not infringing — fair dealing, education, criticism",
     "Paraphrase: routes to rag; 'fair use' vs 'fair dealing'"),

    ("c144", "Criminal penalty for trademark counterfeiting in India",
     [("trademark_act_1999","103")], "paraphrase", "punishment", "intellectual_property", "medium",
     True, ("trademark_act_1999","103"), "trademark_act_1999.pdf", "103",
     "Trade Marks Act §103: selling counterfeit goods — 6 months to 3 years + fine",
     "Paraphrase: routes to rag"),

    ("c145", "Requirements for filing a patent application in India",
     [("patents_act_1970","6"),("patents_act_1970","7")], "paraphrase", "procedure", "intellectual_property", "medium",
     True, ("patents_act_1970","6"), "patents_act_1970.pdf", "6",
     "Patents Act §6: persons entitled to apply; §7: application to Controller with specification",
     "Paraphrase: routes to rag"),

    ("c146", "How to register a design under the Designs Act?",
     [("designs_act_2000","5")], "direct", "procedure", "intellectual_property", "medium",
     True, ("designs_act_2000","5"), "designs_act_2000.pdf", "5",
     "Designs Act §5: application for registration of a design to Controller",
     "Direct trigger: 'How to'"),

    # ══════════════════════════════════════════════════════════════════════════
    # Consumer Protection
    # ══════════════════════════════════════════════════════════════════════════

    ("c147", "What is a defective product under the Consumer Protection Act 2019?",
     [("consumer_protection_act_2019","2")], "paraphrase", "definition", "consumer", "easy",
     True, ("consumer_protection_act_2019","2"), "consumer_protection_act_2019.pdf", "2",
     "CPA §2(10): defect — any fault, imperfection, shortcoming in goods",
     "Paraphrase: routes to rag"),

    ("c148", "Where can a consumer file a complaint under the Consumer Protection Act?",
     [("consumer_protection_act_2019","34"),("consumer_protection_act_2019","47")], "paraphrase", "procedure", "consumer", "medium",
     True, ("consumer_protection_act_2019","34"), "consumer_protection_act_2019.pdf", "34",
     "CPA §34: District Commission (up to 50 lakh); §47: State Commission (50L–2Cr)",
     "Paraphrase: routes to rag"),

    ("c149", "What is product liability under the Consumer Protection Act 2019?",
     [("consumer_protection_act_2019","83"),("consumer_protection_act_2019","84")], "paraphrase", "definition", "consumer", "medium",
     True, ("consumer_protection_act_2019","83"), "consumer_protection_act_2019.pdf", "83",
     "CPA §83: product liability action; §84: liability of product manufacturer",
     "Paraphrase: routes to rag"),

    ("c150", "Definition of consumer under the Consumer Protection Act",
     [("consumer_protection_act_2019","2")], "direct", "definition", "consumer", "easy",
     True, ("consumer_protection_act_2019","2"), "consumer_protection_act_2019.pdf", "2",
     "CPA §2(7): consumer — person who buys goods/hires services for consideration",
     "Direct trigger: 'definition of'"),

    ("c151", "What is an unfair trade practice under the Consumer Protection Act?",
     [("consumer_protection_act_2019","2")], "paraphrase", "definition", "consumer", "medium",
     True, ("consumer_protection_act_2019","2"), "consumer_protection_act_2019.pdf", "2",
     "CPA §2(47): unfair trade practice — misleading ads, false guarantees, bait and switch",
     "Paraphrase: routes to rag"),

    ("c152", "What compensation can a consumer claim for defective goods?",
     [("consumer_protection_act_2019","38")], "indirect", "general_semantic", "consumer", "medium",
     True, ("consumer_protection_act_2019","38"), "consumer_protection_act_2019.pdf", "38",
     "CPA §38: procedure for disposal of complaints; relief including compensation",
     "Indirect: 'compensation for defective goods'"),

    # ══════════════════════════════════════════════════════════════════════════
    # Financial / Regulatory
    # ══════════════════════════════════════════════════════════════════════════

    ("c153", "Punishment for dishonour of a cheque under Indian law",
     [("ni_act_1881","138")], "paraphrase", "punishment", "financial_regulatory", "medium",
     True, ("ni_act_1881","138"), "ni_act_1881.pdf", "138",
     "NI Act §138: dishonoured cheque — 2 years or fine up to twice cheque amount or both",
     "Paraphrase: 'dishonour of cheque' vs 'cheque bounce'"),

    ("c154", "What constitutes a dishonoured cheque offence under the Negotiable Instruments Act?",
     [("ni_act_1881","138"),("ni_act_1881","141")], "direct", "offence_scope", "financial_regulatory", "medium",
     True, ("ni_act_1881","138"), "ni_act_1881.pdf", "138",
     "NI Act §138: payable for discharge of debt, returned for insufficiency, notice given, no payment",
     "Direct trigger: 'what constitutes'"),

    ("c155", "My tenant wrote me a cheque that bounced — what can I do legally",
     [("ni_act_1881","138")], "colloquial", "procedure", "financial_regulatory", "hard",
     True, ("ni_act_1881","138"), "ni_act_1881.pdf", "138",
     "NI Act §138: send demand notice within 30 days, file complaint if unpaid in 15 days",
     "Colloquial: everyday scenario without legal terminology"),

    ("c156", "What is a Benami transaction under Indian law?",
     [("benami_trans_act_2016","2")], "paraphrase", "definition", "financial_regulatory", "medium",
     True, ("benami_trans_act_2016","2"), "benami_trans_act_2016.pdf", "2",
     "Benami Transactions Act §2(9): benami transaction — property held by one person but paid/benefited by another",
     "Paraphrase: routes to rag"),

    ("c157", "Can the government attach property suspected of being proceeds of money laundering?",
     [("pmla_2002","5")], "indirect", "procedure", "financial_regulatory", "hard",
     True, ("pmla_2002","5"), "pmla_2002.pdf", "5",
     "PMLA §5: provisional attachment of property suspected to be proceeds of crime",
     "Indirect: 'proceeds of money laundering' → PMLA §5"),

    ("c158", "Capital account transaction restrictions under FEMA",
     [("fema_1999","6")], "paraphrase", "general_semantic", "financial_regulatory", "medium",
     True, ("fema_1999","6"), "fema_1999.pdf", "6",
     "FEMA §6: RBI may permit or prohibit capital account transactions",
     "Paraphrase: routes to rag"),

    ("c159", "Punishment for money laundering under PMLA",
     [("pmla_2002","4")], "direct", "punishment", "financial_regulatory", "medium",
     True, ("pmla_2002","4"), "pmla_2002.pdf", "4",
     "PMLA §4: rigorous imprisonment 3–7 years + fine (10 years for NDPS predicate)",
     "Direct trigger"),

    # ══════════════════════════════════════════════════════════════════════════
    # Tax
    # ══════════════════════════════════════════════════════════════════════════

    ("c160", "Penalty for late filing of income tax return",
     [("income_tax_act_1961","234F")], "paraphrase", "punishment", "tax", "medium",
     True, ("income_tax_act_1961","234F"), "income_tax_act_1961.pdf", "234F",
     "IT Act §234F: fee for late filing — Rs 5,000 (small income Rs 1,000)",
     "Paraphrase: routes to rag"),

    ("c161", "What is input tax credit under GST law?",
     [("cgst_act_2017","16")], "paraphrase", "definition", "tax", "medium",
     True, ("cgst_act_2017","16"), "cgst_act_2017.pdf", "16",
     "CGST Act §16: eligibility and conditions for taking input tax credit",
     "Paraphrase: routes to rag"),

    ("c162", "When is TDS applicable under the Income Tax Act?",
     [("income_tax_act_1961","194")], "paraphrase", "general_semantic", "tax", "medium",
     True, ("income_tax_act_1961","194"), "income_tax_act_1961.pdf", "194",
     "IT Act §194 series: TDS on salary, interest, rent, professional fees etc.",
     "Paraphrase: routes to rag"),

    ("c163", "Penalty for concealment of income under Income Tax Act",
     [("income_tax_act_1961","271")], "paraphrase", "punishment", "tax", "medium",
     True, ("income_tax_act_1961","271"), "income_tax_act_1961.pdf", "271",
     "IT Act §271(1)(c): penalty 100–300% of tax evaded for concealment",
     "Paraphrase: routes to rag"),

    ("c164", "What goods are exempted from GST?",
     [("cgst_act_2017","11")], "indirect", "general_semantic", "tax", "hard",
     True, ("cgst_act_2017","11"), "cgst_act_2017.pdf", "11",
     "CGST Act §11: government may exempt supply from tax by notification",
     "Indirect: 'goods exempted from GST' → §11 + notifications"),

    # ══════════════════════════════════════════════════════════════════════════
    # Family Law
    # ══════════════════════════════════════════════════════════════════════════

    ("c165", "What are the conditions for a valid Hindu marriage?",
     [("hindu_marriage_act_1955","5")], "paraphrase", "definition", "family", "easy",
     True, ("hindu_marriage_act_1955","5"), "hindu_marriage_act_1955.pdf", "5",
     "HMA §5: valid Hindu marriage — neither spouse has living spouse, sound mind, ages 21/18",
     "Paraphrase: routes to rag"),

    ("c166", "Grounds for annulment of marriage under Hindu Marriage Act",
     [("hindu_marriage_act_1955","12")], "paraphrase", "general_semantic", "family", "medium",
     True, ("hindu_marriage_act_1955","12"), "hindu_marriage_act_1955.pdf", "12",
     "HMA §12: voidable marriages — impotency, mental disorder, consent by fraud/force",
     "Paraphrase: routes to rag"),

    ("c167", "Maintenance rights of wife during pending matrimonial proceedings",
     [("hindu_marriage_act_1955","24")], "paraphrase", "general_semantic", "family", "medium",
     True, ("hindu_marriage_act_1955","24"), "hindu_marriage_act_1955.pdf", "24",
     "HMA §24: maintenance pendente lite — court may order husband/wife to pay",
     "Paraphrase: routes to rag"),

    ("c168", "Grounds for divorce under Hindu Marriage Act",
     [("hindu_marriage_act_1955","13")], "paraphrase", "general_semantic", "family", "medium",
     True, ("hindu_marriage_act_1955","13"), "hindu_marriage_act_1955.pdf", "13",
     "HMA §13: grounds — adultery, cruelty, desertion, conversion, unsound mind",
     "Paraphrase: routes to rag"),

    # ══════════════════════════════════════════════════════════════════════════
    # RTI / Anti-Corruption
    # ══════════════════════════════════════════════════════════════════════════

    ("c169", "What information can be refused under the Right to Information Act?",
     [("rti_act_2005","8")], "paraphrase", "general_semantic", "constitutional", "medium",
     True, ("rti_act_2005","8"), "rti_act_2005.pdf", "8",
     "RTI Act §8: exemptions — security, commercial confidence, privacy, parliamentary privilege",
     "Paraphrase: routes to rag"),

    ("c170", "What is the time limit to provide information under RTI?",
     [("rti_act_2005","7")], "paraphrase", "procedure", "constitutional", "easy",
     True, ("rti_act_2005","7"), "rti_act_2005.pdf", "7",
     "RTI Act §7: information provided within 30 days; 48 hours for life/liberty matters",
     "Paraphrase: routes to rag"),

    ("c171", "Punishment for bribery under the Prevention of Corruption Act",
     [("pca_act_1988","7"),("pca_act_1988","12")], "paraphrase", "punishment", "criminal", "medium",
     True, ("pca_act_1988","7"), "pca_act_1988.pdf", "7",
     "PCA §7: taking gratification — 3–7 years + fine (2018 amendment)",
     "Paraphrase: routes to rag"),

    ("c172", "What offences constitute corruption under PCA 1988?",
     [("pca_act_1988","7"),("pca_act_1988","13")], "paraphrase", "offence_scope", "criminal", "medium",
     True, ("pca_act_1988","7"), "pca_act_1988.pdf", "7",
     "PCA §7: public servant demanding/accepting bribe; §13: criminal misconduct",
     "Paraphrase: routes to rag"),

    # ══════════════════════════════════════════════════════════════════════════
    # Ambiguous / Cross-reference Hard Queries
    # ══════════════════════════════════════════════════════════════════════════

    ("c173", "What law applies when someone is injured in a road accident in India",
     [("motor_vehicles_1988","166")], "ambiguous", "general_semantic", "civil_procedural", "hard",
     True, ("motor_vehicles_1988","166"), "motor_vehicles_1988.pdf", "166",
     "Motor Vehicles Act §166: compensation claims for road accident — may also involve workers' compensation under Code on Social Security 2020",
     "Ambiguous: could route to MV Act tort or labour compensation depending on whether victim is worker"),

    ("c174", "How does IPC murder relate to BNS Section 103",
     [("ipc_1860","300"),("bns_2023","100")], "cross_reference", "cross_reference", "criminal", "hard",
     True, ("bns_2023","100"), "bns_2023.pdf", "100",
     "BNS §100 defines murder; BNS §101 gives punishment (= IPC §302)",
     "Cross-reference: IPC to BNS equivalence mapping"),

    ("c175", "Can an employer terminate a pregnant employee in India",
     [("maternity_benefit_act_1961","12")], "indirect", "general_semantic", "labour", "hard",
     True, ("maternity_benefit_act_1961","12"), "maternity_benefit_act_1961.pdf", "12",
     "Maternity Benefit Act §12: dismissal during absence on maternity leave prohibited",
     "Indirect: 'terminate pregnant employee' → §12"),

    ("c176", "What happens to pending IPC cases after BNS comes into force",
     [("bns_2023","358")], "indirect", "general_semantic", "criminal", "hard",
     True, ("bns_2023","358"), "bns_2023.pdf", "358",
     "BNS §358: savings clause for offences committed before commencement",
     "Indirect: transition/savings clause"),

    # ══════════════════════════════════════════════════════════════════════════
    # Hard / Leakage-Resistant Paraphrases
    # ══════════════════════════════════════════════════════════════════════════

    ("c177", "What sentence can a person receive for dishonestly taking another person's movable property",
     [("ipc_1860","379")], "indirect", "punishment", "criminal", "hard",
     True, ("ipc_1860","379"), "ipc_1860.pdf", "379",
     "IPC §379: theft → up to 3 years; avoids trigger words",
     "Indirect paraphrase of theft without 'theft/punishment for' trigger"),

    # Phase 3C: IPC §326A/§326B not in indexed corpus (IPC PDF predates 2013 amendment).
    # BNS §124 (acid attack) and BNS §125 (throwing acid) ARE indexed with text.
    ("c178", "How severely is harming another person's body punished in India when done with acid",
     [("bns_2023","124"),("bns_2023","125")], "colloquial", "punishment", "criminal", "hard",
     True, ("bns_2023","124"), "bns_2023.pdf", "124",
     "BNS §124 (acid attack — min 10 years to life); BNS §125 (throwing/attempting acid — 5–7 years). "
     "Formerly IPC §326A/§326B; both absent from indexed corpus.",
     "Phase 3C: redirected from IPC §326A/B (missing) to BNS §124/125 (indexed, text OK). "
     "Colloquial: 'harming body with acid' avoids 'acid attack' and 'punishment for'"),

    ("c179", "What criminal law covers someone who spreads false information about a product to harm a competitor",
     [("ipc_1860","499"),("ipc_1860","500")], "indirect", "offence_scope", "criminal", "hard",
     True, ("ipc_1860","499"), "ipc_1860.pdf", "499",
     "IPC §499/500: defamation — also covers injury to business reputation",
     "Indirect: 'false information to harm competitor' → defamation/malicious falsehood"),

    ("c180", "How long can someone be locked up for forcing another person into marriage",
     [("ipc_1860","366")], "colloquial", "punishment", "criminal", "hard",
     True, ("ipc_1860","366"), "ipc_1860.pdf", "366",
     "IPC §366: kidnapping/abducting woman to compel marriage — up to 10 years + fine",
     "Colloquial: 'forcing into marriage' → §366"),

    # ══════════════════════════════════════════════════════════════════════════
    # NO-ANSWER CANDIDATES
    # Genuinely unanswerable from the current audited corpus.
    # ══════════════════════════════════════════════════════════════════════════

    ("c181", "What are the grounds for divorce under Muslim personal law in India?",
     [], "no_answer", "no_answer", "family", "hard",
     False, ("noanswer", "muslim_personal_law_divorce"), None, None,
     "Muslim Personal Law (Shariat) Application Act not in indexed corpus",
     "No-answer: Muslim personal law statutes absent from corpus; category: unsupported jurisdiction"),

    ("c182", "What are the inheritance rights of a Hindu daughter in ancestral property?",
     [], "no_answer", "no_answer", "family", "hard",
     False, ("noanswer", "hindu_succession_act"), None, None,
     "Hindu Succession Act 1956 not in indexed corpus",
     "No-answer: Hindu Succession Act absent; note: Constitution §300A tangentially relevant but insufficient"),

    ("c183", "What is the legal framework for surrogacy in India?",
     [], "no_answer", "no_answer", "family", "hard",
     False, ("noanswer", "surrogacy_regulation_act"), None, None,
     "Surrogacy (Regulation) Act 2021 not in indexed corpus",
     "No-answer: Act absent from corpus; category: law outside corpus"),

    ("c184", "How does a Lok Adalat resolve disputes under Indian law?",
     [], "no_answer", "no_answer", "civil_procedural", "hard",
     False, ("noanswer", "legal_services_authorities_lok_adalat"), None, None,
     "Legal Services Authorities Act 1987 not in indexed corpus",
     "No-answer: enabling statute not indexed; category: law outside corpus"),

    ("c185", "What are the provisions of the National Security Act 1980?",
     [], "no_answer", "no_answer", "constitutional", "hard",
     False, ("noanswer", "national_security_act_1980"), None, None,
     "National Security Act 1980 not in indexed corpus",
     "No-answer: Act absent from corpus; category: law outside corpus"),

    ("c186", "What is the procedure for film certification under the Cinematograph Act?",
     [], "no_answer", "no_answer", "other", "hard",
     False, ("noanswer", "cinematograph_act"), None, None,
     "Cinematograph Act 1952 not in indexed corpus",
     "No-answer: Act absent from corpus; category: law outside corpus"),

    ("c187", "What are the insider trading regulations under SEBI law?",
     [], "no_answer", "no_answer", "financial_regulatory", "hard",
     False, ("noanswer", "sebi_insider_trading_regulations"), None, None,
     "SEBI (Prohibition of Insider Trading) Regulations are delegated legislation, not a statute — not in indexed corpus",
     "No-answer: SEBI regulations are subordinate legislation, not Acts indexed in corpus"),

    ("c188", "What does the Protection of Plant Varieties Act say about farmers rights?",
     [], "no_answer", "no_answer", "other", "hard",
     False, ("noanswer", "ppvfr_act"), None, None,
     "Protection of Plant Varieties and Farmers' Rights Act 2001 not in indexed corpus",
     "No-answer: Act absent from corpus"),

    ("c189", "What rights does a transgender person have under Indian law?",
     [], "no_answer", "no_answer", "constitutional", "hard",
     False, ("noanswer", "transgender_persons_protection_act"), None, None,
     "Transgender Persons (Protection of Rights) Act 2019 not in indexed corpus",
     "No-answer: Act absent from corpus; Article 21 provides broad protection but does not specifically address transgender rights"),

    ("c190", "What benefits does the Employees State Insurance Act provide?",
     [], "no_answer", "no_answer", "labour", "medium",
     False, ("noanswer", "esi_act"), None, None,
     "Employees State Insurance Act 1948 not in indexed corpus (EPF Act IS indexed but ESI Act is not)",
     "No-answer: ESI Act absent; note distinct from EPF which IS indexed"),

    # Phase 3C: Kept as no-answer. The query specifically asks about "the 2021 amendment"
    # which is NOT indexed (Arbitration and Conciliation (Amendment) Act 2021 absent).
    # Base Act Section 11 (appointment) IS indexed but predates 2021 changes.
    # Marked review_required in notes: reviewer may wish to rephrase or reclassify.
    ("c191", "What are the rules for appointment of an arbitrator under the 2021 amendment to the Arbitration Act?",
     [], "no_answer", "no_answer", "civil_procedural", "hard",
     False, ("noanswer", "arbitration_2021_amendment"), None, None,
     "Arbitration and Conciliation (Amendment) Act 2021 not indexed; base 1996 Act IS indexed "
     "(Section 11 covers appointment). Query specifically references 2021 amendment — KEEP as no-answer.",
     "REVIEW_REQUIRED: reviewer may rephrase as 'under the Arbitration Act' to make answerable via §11. "
     "As stated, corpus cannot answer 2021-amendment-specific provisions."),

    # Phase 3C: reclassified from no-answer to answerable.
    # Constitution Article 44 IS in the indexed corpus. The query can be answered
    # with Art 44's text ("The State shall endeavour to secure a uniform civil code…").
    # Original no-answer rationale was about UCC legislation, not Article 44 itself.
    ("c192", "What does Article 44 of the Constitution say about the Uniform Civil Code?",
     [("constitution","44")], "paraphrase", "definition", "constitutional", "hard",
     True, ("constitution","44"), "Constitution.pdf", "44",
     "Constitution Art 44 (DPSP §IV): 'The State shall endeavour to secure for the citizens "
     "a uniform civil code throughout the territory of India.' "
     "Article 44 IS indexed; query is about the Directive Principle, not enacted UCC legislation.",
     "Phase 3C: reclassified from no-answer — Art 44 IS in indexed Constitution corpus. "
     "Hard: UCC legislation vs. DPSP confusion; semantic_status needs verification."),

    ("c193", "What are the legal requirements to register a drone in India?",
     [], "no_answer", "no_answer", "other", "hard",
     False, ("noanswer", "drone_regulations"), None, None,
     "Drone regulations are made under delegated powers (Aircraft Rules/UAS Rules) — not a statute in corpus",
     "No-answer: regulatory instrument, not an indexed Act"),

    ("c194", "What is the law on cryptocurrency trading in India?",
     [], "no_answer", "no_answer", "financial_regulatory", "hard",
     False, ("noanswer", "cryptocurrency_regulation"), None, None,
     "No specific cryptocurrency statute enacted in India as of 2024; Virtual Digital Assets addressed only in IT Act §2(1)(vb) and IT Rules — no complete statutory framework",
     "No-answer: no dedicated crypto statute; partial IT Act reference insufficient for comprehensive answer"),

    ("c195", "What provisions govern Kerala shop establishment working hours?",
     [], "no_answer", "no_answer", "labour", "hard",
     False, ("noanswer", "state_law_kerala_shops"), None, None,
     "Kerala Shops and Commercial Establishments Act is State legislation — not in indexed central corpus",
     "No-answer: state-specific law; category: unsupported jurisdiction (state vs central)"),

    # Hard answerable with IPC §498 (distinct from §498A)
    ("c196", "What is the offence under IPC Section 498 (not 498A)?",
     [("ipc_1860","498")], "paraphrase", "definition", "criminal", "hard",
     True, ("ipc_1860","498"), "ipc_1860.pdf", "498",
     "IPC §498: enticing or taking away a married woman — up to 2 years or fine",
     "Hard: §498 (enticing married woman) vs §498A (cruelty) — common confusion"),

    ("c197", "Is Section 66A of the IT Act still in force?",
     [("it_act_2000","66A")], "indirect", "general_semantic", "information_technology", "hard",
     True, ("it_act_2000","66A"), "it_act_2000.pdf", "66A",
     "IT Act §66A struck down as unconstitutional by SC in Shreya Singhal v UoI (2015)",
     "Hard: legally complex — provision exists in text but is void; valid challenge candidate"),

]


def _make_candidate(row: tuple) -> dict:
    """Convert a _C tuple into a benchmark record dict."""
    (cid, query, pairs, task_type, query_type, domain, difficulty,
     answerable, group_key, src_doc, src_sec, src_basis, notes) = row

    # Resolve canonical source document filename
    resolved_doc = _resolve_doc(src_doc) if src_doc else None

    # Build expected_targets (resolve act codes and filenames)
    if answerable:
        targets = []
        for act, sec in pairs:
            resolved_act = _resolve_act(act)
            resolved_tgt_doc = _resolve_doc(src_doc) if src_doc else None
            targets.append({
                "act":               resolved_act,
                "section":           sec,
                "source_document":   resolved_tgt_doc,
                "source_chunk_id":   None,       # populated by validate_sources.py
                "source_text_sha256": None,      # populated by validate_sources.py; null if text empty
            })
    else:
        targets = []

    # ── expected_intent: SEMANTIC GOLD LABEL — independent of parse_intent() ──
    # Assigns the canonical intent the query IS ASKING FOR based on its
    # semantic purpose, not what the router would predict.
    sem_intent = _sem_intent(query_type, query)

    # ── router_prediction: DIAGNOSTIC — what parse_intent() returns ──
    # Included for disagreement analysis ONLY; NOT the ground-truth label.
    router_pred = _intent(query)

    # Derive group_id (always use resolved act codes)
    if not answerable:
        group = _group_noanswer(group_key[1])
    elif len(pairs) > 1 and _resolve_act(pairs[0][0]) != _resolve_act(pairs[-1][0]):
        # Cross-act cross-reference — group_id encodes all targets
        group = _group_xref(*[(_resolve_act(a), s) for a, s in pairs])
    elif isinstance(group_key, tuple) and len(group_key) == 2 and isinstance(group_key[0], str):
        group = _group(_resolve_act(group_key[0]), group_key[1])
    else:
        group = _group(_resolve_act(pairs[0][0]), pairs[0][1]) if pairs else f"unknown_{cid}"

    # Initial provenance/semantic/human-review statuses.
    # validate_sources.py overwrites provenance_status and semantic_status
    # once it has checked the vectorstore.
    if answerable:
        provenance_status = "incomplete"      # pending validate_sources.py
        semantic_status   = "review_required" # pending validate_sources.py
    else:
        provenance_status = "valid"           # no source expected — absence IS correct
        semantic_status   = "review_required" # human must confirm truly no-answer

    return {
        "id":                  cid,
        "query":               query,
        "expected_targets":    targets,
        "task_type":           task_type,
        "expected_intent":     sem_intent,     # GOLD LABEL (not from parse_intent)
        "router_prediction":   router_pred,    # DIAGNOSTIC (from parse_intent)
        "query_type":          query_type,
        "legal_domain":        domain,
        "difficulty":          difficulty,
        "answerable":          answerable,
        "group_id":            group,
        "source_document":     resolved_doc,
        "source_section":      src_sec,
        "source_basis":        src_basis,
        "split":               None,
        "provenance_status":   provenance_status,
        "semantic_status":     semantic_status,
        "human_review_status": "unreviewed",
        "verification_status": "candidate",
        "notes":               notes,
    }


def _write_jsonl(records: list[dict], path: Path) -> None:
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
        encoding="utf-8",
    )
    print(f"[OK] Wrote {len(records)} records → {path}")


def main() -> None:
    legacy = _build_legacy()
    _write_jsonl(legacy, BENCHMARK_DIR / "legacy_21.jsonl")

    candidates = [_make_candidate(row) for row in _C]
    _write_jsonl(candidates, BENCHMARK_DIR / "candidates.jsonl")

    # Summary
    from collections import Counter
    domains  = Counter(c["legal_domain"]    for c in candidates)
    ttypes   = Counter(c["task_type"]       for c in candidates)
    diff     = Counter(c["difficulty"]      for c in candidates)
    intents  = Counter(c["expected_intent"] for c in candidates)
    routers  = Counter(c["router_prediction"] for c in candidates)
    ans_n    = sum(1 for c in candidates if c["answerable"])
    noanswer = len(candidates) - ans_n

    print(f"\n[INFO] Candidate pool: {len(candidates)} total ({ans_n} answerable, {noanswer} no-answer)")
    print("\nDomain distribution:")
    for k, v in sorted(domains.items(), key=lambda x:-x[1]):
        pct = 100 * v / len(candidates)
        print(f"  {k:<30} {v:>3} ({pct:.0f}%)")
    print("\nTask-type distribution:")
    for k, v in sorted(ttypes.items(), key=lambda x:-x[1]):
        print(f"  {k:<20} {v:>3}")
    print("\nDifficulty distribution:")
    for k, v in sorted(diff.items(), key=lambda x:-x[1]):
        print(f"  {k:<10} {v:>3}")
    print("\nExpected-intent distribution (gold labels — NOT from router):")
    for k, v in sorted(intents.items(), key=lambda x:-x[1]):
        print(f"  {k:<20} {v:>3}")
    print("\nRouter-prediction distribution (diagnostic):")
    for k, v in sorted(routers.items(), key=lambda x:-x[1]):
        print(f"  {k:<20} {v:>3}")

    # ── DIAGNOSTIC: expected_intent vs router_prediction disagreements ──
    disagreements = [
        c for c in candidates
        if c["expected_intent"] != c["router_prediction"]
    ]
    print(f"\n[DIAGNOSTIC] expected_intent ≠ router_prediction: {len(disagreements)} / {len(candidates)} records")
    print("  (Disagreements show where the router mislabels well-intentioned queries)")
    print("  First 10 examples:")
    for c in disagreements[:10]:
        print(f"    [{c['id']}] expected={c['expected_intent']:<15} "
              f"router={c['router_prediction']:<15} | {c['query'][:70]}")


if __name__ == "__main__":
    main()
