"""
Canonical CLI for India Legal AI.

Commands that genuinely work without the private corpus:
    legal-ai demo          Offline sample demo (no PDFs / vectorstore needed)

Commands that require the local corpus / index:
    legal-ai serve         Start the FastAPI server
    legal-ai corpus-audit  Audit corpus_manifest.csv
    legal-ai evaluate      Run the 21-query evaluation suite

All corpus-dependent commands fail clearly with an actionable message
if the vectorstore or PDFs are absent.
"""
import argparse
import json
import sys
from pathlib import Path


# ─── OFFLINE SAMPLE DEMO ─────────────────────────────────────────────────────

def cmd_demo(args) -> None:
    """
    Run an offline retrieval demo using committed tiny fixtures.

    ┌─────────────────────────────────────────────────────────────────────────┐
    │  OFFLINE SAMPLE DEMO — uses committed fixture data, NOT the 69k index  │
    │  Results are from fixtures/sample_chunks.json, not retrieved from the  │
    │  real vectorstore.  Install and build the corpus for real retrieval.   │
    └─────────────────────────────────────────────────────────────────────────┘
    """
    from legal_ai.config import SAMPLE_CHUNKS_FILE
    from legal_ai.intents.classifier import parse_intent

    BANNER = (
        "\n"
        "╔══════════════════════════════════════════════════════════════════╗\n"
        "║   OFFLINE SAMPLE DEMO  —  India Legal AI                        ║\n"
        "║   Data source: fixtures/sample_chunks.json  (committed fixture) ║\n"
        "║   NOT real retrieval from the 14,146-chunk vectorstore.          ║\n"
        "╚══════════════════════════════════════════════════════════════════╝"
    )
    print(BANNER)

    if not SAMPLE_CHUNKS_FILE.exists():
        print(f"\n[ERROR] Fixture file not found: {SAMPLE_CHUNKS_FILE}")
        sys.exit(1)

    with open(SAMPLE_CHUNKS_FILE, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    demo_queries = [
        "What is the punishment for theft?",
        "Define robbery",
        "What constitutes culpable homicide?",
        "Punishment for murder",
        "How to file an FIR?",
    ]

    for query in demo_queries:
        intent, topic = parse_intent(query)
        keywords = query.lower().split()
        hits = [
            c for c in chunks
            if any(kw in c.get("text", "").lower() or kw in c.get("title", "").lower()
                   for kw in keywords)
        ][:2]

        print(f"\n{'─'*68}")
        print(f"Query  : {query}")
        print(f"Intent : {intent}  |  Topic: {topic or '(none)'}")
        if hits:
            for hit in hits:
                print(f"  [{hit['code'].upper()} § {hit['section']}] {hit['title']}")
                print(f"    {hit['text'][:120]}…")
        else:
            print("  (no matching fixture found — use real corpus for full retrieval)")

    print(f"\n{'═'*68}")
    print("Demo complete.  To use real retrieval:")
    print("  1. Place PDFs in data/raw/central/")
    print("  2. from legal_ai.ingestion.indexer import build_vectorstore")
    print("     build_vectorstore()")
    print("  3. legal-ai serve   (or: uvicorn legal_ai.api.app:app)")
    print(f"{'═'*68}\n")


# ─── SERVE ────────────────────────────────────────────────────────────────────

def cmd_serve(args) -> None:
    """Start the FastAPI server."""
    try:
        import uvicorn
    except ImportError:
        print("[ERROR] uvicorn not installed.  pip install uvicorn")
        sys.exit(1)

    host = getattr(args, "host", "0.0.0.0")
    port = getattr(args, "port", 8000)
    print(f"[INFO] Starting India Legal AI API on http://{host}:{port}")
    print(f"[INFO] API docs: http://localhost:{port}/docs")
    print("[INFO] Vectorstore loads lazily on first request.")
    uvicorn.run("legal_ai.api.app:app", host=host, port=port, reload=False)


# ─── CORPUS AUDIT ─────────────────────────────────────────────────────────────

def cmd_corpus_audit(args) -> None:
    """Audit corpus_manifest.csv."""
    from legal_ai.config import _ROOT
    import subprocess, sys
    manifest_script = _ROOT / "scripts" / "build_manifest.py"
    if not manifest_script.exists():
        print("[ERROR] scripts/build_manifest.py not found")
        sys.exit(1)
    subprocess.run(
        [sys.executable, str(manifest_script), "--audit-only"],
        check=False,
    )


# ─── EVALUATE ────────────────────────────────────────────────────────────────

def cmd_evaluate(args) -> None:
    """Run the 21-query evaluation suite."""
    from legal_ai.config import VECTOR_DIR, _ROOT
    if not VECTOR_DIR.exists():
        print("[ERROR] Vectorstore not found.  Build it first:")
        print("  from legal_ai.ingestion.indexer import build_vectorstore")
        print("  build_vectorstore()")
        sys.exit(1)

    import subprocess
    eval_script = _ROOT / "scripts" / "evaluate.py"
    save_path   = args.save if hasattr(args, "save") and args.save else None
    cmd = [sys.executable, str(eval_script)]
    if save_path:
        cmd += ["--save", save_path]
    subprocess.run(cmd, check=False)


# ─── MAIN ────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        prog="legal-ai",
        description="India Legal AI — canonical CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Commands that work without the private corpus:\n"
            "  legal-ai demo\n\n"
            "Commands that require local PDFs and vectorstore:\n"
            "  legal-ai serve\n"
            "  legal-ai corpus-audit\n"
            "  legal-ai evaluate\n"
        ),
    )

    sub = parser.add_subparsers(dest="command", metavar="command")

    # demo
    p_demo = sub.add_parser("demo", help="Offline sample demo (no corpus needed)")
    p_demo.set_defaults(func=cmd_demo)

    # serve
    p_serve = sub.add_parser("serve", help="Start FastAPI server")
    p_serve.add_argument("--host", default="0.0.0.0")
    p_serve.add_argument("--port", type=int, default=8000)
    p_serve.set_defaults(func=cmd_serve)

    # corpus-audit
    p_audit = sub.add_parser("corpus-audit", help="Audit corpus_manifest.csv")
    p_audit.set_defaults(func=cmd_corpus_audit)

    # evaluate
    p_eval = sub.add_parser("evaluate", help="Run 21-query evaluation suite")
    p_eval.add_argument("--save", metavar="PATH",
                        help="Save results JSON (e.g. results/eval.json)")
    p_eval.set_defaults(func=cmd_evaluate)

    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
