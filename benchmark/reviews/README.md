# Review audit trail

These files document the **AI-assisted source-evidence review** that produced
the frozen `v0.9-source-reviewed` held-out set.

They are **not** the evaluable benchmark. Use:

- `../test_v0.9.jsonl` — evaluable held-out test
- `../dev_v0.9.jsonl` — development split
- `../review_required.jsonl` — uncertain quarantined records
- `../rejected_from_test_review.jsonl` — REJECT audit trail

| File | Role |
|------|------|
| `test_review_pack.csv` | Generated pack for the original 65 proposed test records |
| `test_review_pack.md` | Human-readable pack with source excerpts |
| `test_review_pack_reviewed.csv` | External AI-assisted decisions (APPROVE/EDIT/REJECT/UNCERTAIN) |
| `test_review_summary.md` | Reviewer summary notes |
| `build_test_review_pack.py` | Script that generated the pack (source/label review only; no retrieval) |

This review is **not** human/legal-expert verification.
