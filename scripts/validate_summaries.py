import json
from pathlib import Path

SUMMARY_FILE = Path("data/processed/central/summaries.jsonl")
LOG_FILE = Path("scripts/summary_validation_report.txt")

empty_summaries = []
missing_fields = []

with open(SUMMARY_FILE, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        try:
            entry = json.loads(line)
            summary = entry.get("summary", "").strip()
            eid = entry.get("id")
            meta = entry.get("metadata")

            if not summary:
                empty_summaries.append(eid or f"[line {i}]")

            if not eid or not summary or not meta:
                missing_fields.append(eid or f"[line {i}]")

        except Exception as e:
            missing_fields.append(f"[line {i}] error: {str(e)}")

# Save report
with open(LOG_FILE, "w", encoding="utf-8") as f:
    f.write("🔎 Summary Validation Report\n")
    f.write("===========================\n\n")
    f.write(f"Total empty summaries: {len(empty_summaries)}\n")
    for s in empty_summaries[:10]:
        f.write(f" - Empty: {s}\n")
    f.write("\n")
    f.write(f"Total entries with missing fields: {len(missing_fields)}\n")
    for m in missing_fields[:10]:
        f.write(f" - Missing: {m}\n")

print(f"✅ Validation complete. See log at: {LOG_FILE}")
