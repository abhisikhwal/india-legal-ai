"""
Retrieval Evaluation Script
============================
Measures how accurately the RAG system retrieves ground-truth statute sections.

Usage (from project root):
    python scripts/evaluate.py

Metrics reported:
  - Hit@1        : correct section found in top-1 result
  - Hit@3        : correct section found in top-3 results
  - Hit@5        : correct section found in top-5 results
  - Intent Acc.  : % of queries where intent is classified correctly
  - Mean Rank    : mean rank of first relevant result among successful
                   queries (misses excluded; NOT Mean Reciprocal Rank)

Phase 2A fix: section matching now uses word-boundary regex so that
  section "379" does NOT match "1379", "3790", or "379A".
"""

import re
import sys
import time
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# ─── Ground-truth Q&A pairs ──────────────────────────────────────────────────
# Format: (query, expected_intent, expected_act_code, expected_section)
# expected_section : str or list of acceptable sections
# expected_act_code: None means any act

EVAL_SET = [
    # IPC / BNS — Theft
    ("What is the punishment for theft?",           "punishment",    "ipc_1860",     ["378", "379"]),
    ("Define theft",                                "rag",           "ipc_1860",     ["378"]),
    ("What constitutes theft?",                     "offence_scope", "ipc_1860",     ["378"]),
    ("Minimum punishment for theft",                "penalty_min",   "ipc_1860",     ["379"]),

    # IPC / BNS — Murder
    ("Punishment for murder",                       "punishment",    "ipc_1860",     ["302"]),
    ("What is the maximum punishment for murder?",  "penalty_max",   "ipc_1860",     ["302"]),
    ("Define murder",                               "rag",           "ipc_1860",     ["300"]),

    # IPC — Robbery & Extortion
    ("Define robbery",                              "rag",           "ipc_1860",     ["390"]),
    ("Punishment for robbery",                      "punishment",    "ipc_1860",     ["392"]),
    ("What constitutes extortion?",                 "offence_scope", "ipc_1860",     ["383"]),

    # IPC — Other offences
    ("Punishment for cheating",                     "punishment",    "ipc_1860",     ["420", "417"]),
    ("Define defamation",                           "rag",           "ipc_1860",     ["499"]),
    ("Punishment for defamation",                   "punishment",    "ipc_1860",     ["500"]),
    ("What constitutes culpable homicide?",         "offence_scope", "ipc_1860",     ["299"]),
    ("Punishment for rape",                         "punishment",    "ipc_1860",     ["376"]),

    # CrPC / BNSS — Procedure
    ("How to file an FIR?",                         "procedure",     "crpc_1973",    ["154"]),
    ("Bail conditions for bailable offence",        "bail",          "crpc_1973",    ["436"]),
    ("Procedure for bail in non-bailable offence",  "bail",          "crpc_1973",    ["437"]),

    # Constitution
    ("Right to equality under Constitution",        "rag",           "constitution", ["14"]),
    ("Freedom of speech and expression",            "rag",           "constitution", ["19"]),

    # BNS 2023 (new criminal law)
    ("Punishment for theft under BNS",              "punishment",    "bns_2023",     ["303", "304"]),
]

# ─── Section-matching helpers ─────────────────────────────────────────────────


def _section_matches(section: str, expected: str) -> bool:
    """
    Return True if `section` represents the same legal section as `expected`.

    Rules:
    - Exact string match (e.g. "379" == "379")
    - Word-boundary match: "379" in "Section 379" but NOT in "1379" / "379A"
    - Leading/trailing whitespace is stripped.

    "379" must NOT match "1379", "3790", or "379A" unless an explicit
    normalisation rule documents the equivalence.
    """
    section  = section.strip()
    expected = str(expected).strip()

    if section == expected:
        return True

    # word-boundary check: no digit or letter immediately before/after
    pattern = r'(?<![0-9A-Za-z])' + re.escape(expected) + r'(?![0-9A-Za-z])'
    return bool(re.search(pattern, section))


def section_in_results(df, expected_act: Optional[str],
                        expected_sections: list, top_k: int) -> bool:
    """Return True if any expected section appears in the top-k rows."""
    if df is None or df.empty:
        return False
    subset = df.head(top_k)
    for _, row in subset.iterrows():
        section = str(row.get("section", "")).strip()
        code    = str(row.get("code",    "")).strip().lower()
        for exp_sec in expected_sections:
            if _section_matches(section, exp_sec):
                if expected_act is None or expected_act.lower() in code:
                    return True
    return False


def rank_of_correct(df, expected_act: Optional[str],
                    expected_sections: list) -> Optional[int]:
    """Return the 1-based rank of the first correct result, or None."""
    if df is None or df.empty:
        return None
    for rank, (_, row) in enumerate(df.iterrows(), start=1):
        section = str(row.get("section", "")).strip()
        code    = str(row.get("code",    "")).strip().lower()
        for exp_sec in expected_sections:
            if _section_matches(section, exp_sec):
                if expected_act is None or expected_act.lower() in code:
                    return rank
    return None


# ─── Evaluation runner ────────────────────────────────────────────────────────


def run_evaluation(top_k: int = 5):
    try:
        from app.backend.rag_agent import answer
        from app.backend.intents  import parse_intent
    except Exception as e:
        print(f"❌ Could not load RAG pipeline: {e}")
        print("   Build the vectorstore first:")
        print("   from app.backend.statutes import build_vectorstore; build_vectorstore()")
        return

    print("\n" + "=" * 72)
    print(f"  India Legal AI — Retrieval Evaluation  (top_k={top_k})")
    print("=" * 72)

    p_at_1 = p_at_3 = p_at_5 = intent_correct = 0
    ranks: list     = []
    latencies: list = []
    n = len(EVAL_SET)

    col_w = 48
    print(f"\n{'Query':<{col_w}} {'Intent':>12}  H@1  H@3  H@5  Rank")
    print("-" * 72)

    for query, exp_intent, exp_act, exp_sections in EVAL_SET:
        t0         = time.perf_counter()
        results_df = answer(query)
        latency_ms = (time.perf_counter() - t0) * 1000
        latencies.append(latency_ms)

        detected_intent, _ = parse_intent(query)
        intent_match = (detected_intent == exp_intent)
        if intent_match:
            intent_correct += 1

        hit1 = section_in_results(results_df, exp_act, exp_sections, 1)
        hit3 = section_in_results(results_df, exp_act, exp_sections, 3)
        hit5 = section_in_results(results_df, exp_act, exp_sections, 5)
        if hit1: p_at_1 += 1
        if hit3: p_at_3 += 1
        if hit5: p_at_5 += 1

        rank = rank_of_correct(results_df, exp_act, exp_sections)
        if rank:
            ranks.append(rank)

        rank_str    = str(rank) if rank else "—"
        q_short     = query[: col_w - 2] + ".." if len(query) > col_w else query
        intent_flag = "✓" if intent_match else "✗"
        print(
            f"{q_short:<{col_w}} {detected_intent:>12}{intent_flag}"
            f"  {'✓' if hit1 else '·'}    {'✓' if hit3 else '·'}    {'✓' if hit5 else '·'}    {rank_str}"
        )

    mean_rank    = sum(ranks) / len(ranks) if ranks else float("inf")
    mean_latency = sum(latencies) / len(latencies)

    print("\n" + "=" * 72)
    print(f"  RESULTS  (n={n})")
    print("=" * 72)
    print(f"  Hit@1             : {p_at_1}/{n} = {p_at_1/n*100:.1f}%")
    print(f"  Hit@3             : {p_at_3}/{n} = {p_at_3/n*100:.1f}%")
    print(f"  Hit@5             : {p_at_5}/{n} = {p_at_5/n*100:.1f}%")
    print(f"  Intent Accuracy   : {intent_correct}/{n} = {intent_correct/n*100:.1f}%")
    print(f"  Mean Rank (hits)  : {mean_rank:.1f}  (misses excluded)")
    print(f"  Avg Latency       : {mean_latency:.0f} ms")
    print("=" * 72)
    print()
    print("  Note: Hit@k = at least one expected section in top-k results.")
    print("        Mean Rank excludes queries with no relevant result (misses).")
    print("        Section matching uses word-boundary regex (Phase 2A fix).")
    print()

    return {
        "top_k":                       top_k,
        "n_queries":                   n,
        "hit_at_1":                    round(p_at_1 / n, 4),
        "hit_at_3":                    round(p_at_3 / n, 4),
        "hit_at_5":                    round(p_at_5 / n, 4),
        "hit_at_1_count":              p_at_1,
        "hit_at_3_count":              p_at_3,
        "hit_at_5_count":              p_at_5,
        "intent_accuracy":             round(intent_correct / n, 4),
        "mean_rank_successful_queries": round(mean_rank, 2) if ranks else None,
        "avg_latency_ms":              round(mean_latency, 1),
        "embedding_model":             "all-MiniLM-L6-v2",
        "distance_metric":             "cosine",
        "max_cosine_distance":         0.35,
        "corpus_documents":            133,
        "text_producing_documents":    132,
        "indexed_chunks":              69357,
    }


def save_results(results: dict, path: str = "eval_results.json"):
    """
    Save evaluation results as machine-readable JSON.

    Proposed schema:
    {
      "run_date": "ISO8601",
      "top_k": 5,
      "n_queries": 21,
      "hit_at_1": 0.476,
      "hit_at_3": 0.524,
      "hit_at_5": 0.524,
      "intent_accuracy": 1.0,
      "mean_rank_successful_queries": 1.5,
      "avg_latency_ms": 1416,
      "note": "section matching uses word-boundary regex (Phase 2A)"
    }
    """
    import json, datetime
    results["run_date"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    results["note"] = "section matching uses word-boundary regex (Phase 2A)"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\n  Results saved to {path}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Retrieval evaluation for India Legal AI")
    parser.add_argument("--save", metavar="PATH", default=None,
                        help="Save results to JSON (e.g. results/retrieval_baseline.json)")
    args = parser.parse_args()

    metrics = run_evaluation(top_k=5)
    if args.save and metrics:
        Path(args.save).parent.mkdir(parents=True, exist_ok=True)
        save_results(metrics, path=args.save)
