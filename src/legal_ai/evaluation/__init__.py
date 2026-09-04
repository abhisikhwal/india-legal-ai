"""
legal_ai.evaluation — Rigorous benchmark evaluation package (Phase 3B).

Sub-modules
-----------
schema      : Controlled vocabularies (QUERY_TYPES, LEGAL_DOMAINS, DIFFICULTY_LEVELS,
              VERIFICATION_STATUSES) and record-level schema validation.
metrics     : Reusable metric implementations — Hit@k, MRR, mean rank,
              latency statistics, breakdown reporting.
validator   : Programmatic candidate pool audit (reference validation,
              duplicate detection, distribution tables).
review      : Lightweight review workflow — interactive CLI and CSV export/import.

The legacy evaluation runner lives in scripts/evaluate.py, which now imports
metric helpers from legal_ai.evaluation.metrics.

Usage examples
--------------
    from legal_ai.evaluation.metrics import compute_summary
    from legal_ai.evaluation.schema  import validate_records, QUERY_TYPES
    from legal_ai.evaluation.validator import audit
    python -m legal_ai.evaluation.review --export-csv
    python -m legal_ai.evaluation.validator --candidates benchmark/candidates.jsonl
"""
