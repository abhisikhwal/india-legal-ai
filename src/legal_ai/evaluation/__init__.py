"""
legal_ai.evaluation — Rigorous benchmark evaluation package.

Sub-modules
-----------
schema      : Controlled vocabularies and record-level schema validation.
metrics     : Hit@k, MRR, mean rank, latency statistics, breakdown reporting.
runner      : Canonical retrieval evaluation runner (dense / BM25 / hybrid).
validator   : Programmatic candidate pool audit.
review      : Lightweight review workflow — interactive CLI and CSV export/import.

Usage examples
--------------
    from legal_ai.evaluation.metrics import compute_summary
    from legal_ai.evaluation.runner  import run_retrieval_eval, make_retriever
    from legal_ai.evaluation.schema  import validate_records, QUERY_TYPES
    python -m legal_ai.evaluation.validator --candidates benchmark/candidates.jsonl
"""
