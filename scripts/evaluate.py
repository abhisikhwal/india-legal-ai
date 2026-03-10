"""
Retrieval Evaluation Script
============================
Measures how accurately the RAG system retrieves ground-truth statute sections.

Usage (from project root):
    python scripts/evaluate.py

Metrics reported:
  - Precision@1  : correct section in top-1 result
  - Precision@3  : correct section in top-3 results
  - Precision@5  : correct section in top-5 results
  - Intent Acc.  : % of queries where intent is classified correctly
  - Mean Rank    : average rank of the correct section (lower = better)
"""

import sys
import time
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# ─── Ground-truth Q&A pairs ──────────────────────────────────────────────────
# Format: (query, expected_intent, expected_act_code, expected_section)
# expected_section can be a string or list of acceptable sections.
# expected_act_code can be None if the section should appear in any act.

EVAL_SET = [
    # IPC / BNS — Theft
    ("What is the punishment for theft?",           "punishment",    "ipc_1860",    ["378", "379"]),
    ("Define theft",                                "rag",           "ipc_1860",    ["378"]),
    ("What constitutes theft?",                     "offence_scope", "ipc_1860",    ["378"]),
    ("Minimum punishment for theft",                "penalty_min",   "ipc_1860",    ["379"]),

    # IPC / BNS — Murder
    ("Punishment for murder",                       "punishment",    "ipc_1860",    ["302"]),
    ("What is the maximum punishment for murder?",  "penalty_max",   "ipc_1860",    ["302"]),
    ("Define murder",                               "rag",           "ipc_1860",    ["300"]),

    # IPC — Robbery & Extortion
    ("Define robbery",                              "rag",           "ipc_1860",    ["390"]),
    ("Punishment for robbery",                      "punishment",    "ipc_1860",    ["392"]),
    ("What constitutes extortion?",                 "offence_scope", "ipc_1860",    ["383"]),

    # IPC — Other offences
    ("Punishment for cheating",                     "punishment",    "ipc_1860",    ["420", "417"]),
    ("Define defamation",                           "rag",           "ipc_1860",    ["499"]),
    ("Punishment for defamation",                   "punishment",    "ipc_1860",    ["500"]),
    ("What constitutes culpable homicide?",         "offence_scope", "ipc_1860",    ["299"]),
    ("Punishment for rape",                         "punishment",    "ipc_1860",    ["376"]),

    # CrPC / BNSS — Procedure
    ("How to file an FIR?",                         "procedure",     "crpc_1973",   ["154"]),
    ("Bail conditions for bailable offence",        "bail",          "crpc_1973",   ["436"]),
    ("Procedure for bail in non-bailable offence",  "bail",          "crpc_1973",   ["437"]),

    # Constitution
    ("Right to equality under Constitution",        "rag",           "constitution", ["14"]),
    ("Freedom of speech and expression",            "rag",           "constitution", ["19"]),

    # BNS 2023 (new criminal law)
    ("Punishment for theft under BNS",              "punishment",    "bns_2023",    ["303", "304"]),
]

# ─── Evaluation logic ────────────────────────────────────────────────────────

def section_in_results(df, expected_act: Optional[str], expected_sections: list, top_k: int) -> bool:
    """Check if any expected section appears in the top-k results."""
    if df is None or df.empty:
        return False
    subset = df.head(top_k)
    for _, row in subset.iterrows():
        section = str(row.get("section", "")).strip()
        code = str(row.get("code", "")).strip().lower()
        for exp_sec in expected_sections:
            if str(exp_sec) in section:
                if expected_act is None or expected_act.lower() in code:
                    return True
    return False


def rank_of_correct(df, expected_act: Optional[str], expected_sections: list) -> Optional[int]:
    """Return the 1-based rank of the first correct result, or None."""
    if df is None or df.empty:
        return None
    for rank, (_, row) in enumerate(df.iterrows(), start=1):
        section = str(row.get("section", "")).strip()
        code = str(row.get("code", "")).strip().lower()
        for exp_sec in expected_sections:
            if str(exp_sec) in section:
                if expected_act is None or expected_act.lower() in code:
                    return rank
    return None


def run_evaluation(top_k: int = 5):
    try:
        from app.backend.rag_agent import answer
        from app.backend.intents import parse_intent
    except Exception as e:
        print(f"❌ Could not load RAG pipeline: {e}")
        print("   Build the vector store first: from app.backend.statutes import build_vectorstore; build_vectorstore()")
        return

    print("\n" + "=" * 72)
    print(f"  India Legal AI — Retrieval Evaluation  (top_k={top_k})")
    print("=" * 72)

    p_at_1 = p_at_3 = p_at_5 = intent_correct = 0
    ranks = []
    latencies = []
    n = len(EVAL_SET)

    col_w = 48
    print(f"\n{'Query':<{col_w}} {'Intent':>12}  P@1  P@3  P@5  Rank")
    print("-" * 72)

    for query, exp_intent, exp_act, exp_sections in EVAL_SET:
        # Measure latency
        t0 = time.perf_counter()
        results_df = answer(query)
        latency_ms = (time.perf_counter() - t0) * 1000
        latencies.append(latency_ms)

        # Intent accuracy
        detected_intent, _ = parse_intent(query)
        intent_match = (detected_intent == exp_intent)
        if intent_match:
            intent_correct += 1

        # Precision at k
        hit1 = section_in_results(results_df, exp_act, exp_sections, 1)
        hit3 = section_in_results(results_df, exp_act, exp_sections, 3)
        hit5 = section_in_results(results_df, exp_act, exp_sections, 5)
        if hit1: p_at_1 += 1
        if hit3: p_at_3 += 1
        if hit5: p_at_5 += 1

        rank = rank_of_correct(results_df, exp_act, exp_sections)
        if rank:
            ranks.append(rank)

        rank_str = str(rank) if rank else "—"
        q_short = query[:col_w - 2] + ".." if len(query) > col_w else query
        intent_flag = "✓" if intent_match else "✗"
        print(
            f"{q_short:<{col_w}} {detected_intent:>12}{intent_flag}"
            f"  {'✓' if hit1 else '·'}    {'✓' if hit3 else '·'}    {'✓' if hit5 else '·'}    {rank_str}"
        )

    mean_rank = sum(ranks) / len(ranks) if ranks else float("inf")
    mean_latency = sum(latencies) / len(latencies)

    print("\n" + "=" * 72)
    print(f"  RESULTS  (n={n})")
    print("=" * 72)
    print(f"  Precision@1       : {p_at_1}/{n} = {p_at_1/n*100:.1f}%")
    print(f"  Precision@3       : {p_at_3}/{n} = {p_at_3/n*100:.1f}%")
    print(f"  Precision@5       : {p_at_5}/{n} = {p_at_5/n*100:.1f}%")
    print(f"  Intent Accuracy   : {intent_correct}/{n} = {intent_correct/n*100:.1f}%")
    print(f"  Mean Rank         : {mean_rank:.1f}")
    print(f"  Avg Latency       : {mean_latency:.0f} ms")
    print("=" * 72)
    print("\n  Tip: run again after rebuilding the vector store to compare results.")
    print()


if __name__ == "__main__":
    run_evaluation(top_k=5)
