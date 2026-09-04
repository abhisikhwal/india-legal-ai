# app/backend/intents.py
"""
Canonical intent classifier for India Legal AI.

BUG FIX (Phase 2A): all patterns now use \\?? so the trailing question mark
is optional.  Queries with or without ? classify identically.
"""
import re

# ─── Regex patterns for intent detection ─────────────────────────────────────
# \?? makes the trailing question mark OPTIONAL; queries with or without ? work.

# 1) Minimum / maximum / range of penalty  (checked BEFORE generic punishment)
MIN_PEN_RE   = re.compile(r'(?:minimum|least)\s+(?:punishment|penalty)\s+for\s+(.+?)\s*\??$', re.I)
MAX_PEN_RE   = re.compile(r'(?:maximum|greatest)\s+(?:punishment|penalty)\s+for\s+(.+?)\s*\??$', re.I)
PEN_RANGE_RE = re.compile(r'(?:penalty|punishment)\s+range\s+for\s+(.+?)\s*\??$', re.I)

# 2) Standard "punishment for X"
PUN_RE = re.compile(r'punishment\s+for\s+(.+?)\s*\??$', re.I)

# 3) Definition: "definition of X"  (NOT bare "define X" — that falls to rag)
DEF_RE = re.compile(r'(?:definition|define)\s+of\s+(.+?)\s*\??$', re.I)

# 4) Offence-scope: "what constitutes X?" or "scope of X?"
SCOPE_RE = re.compile(r'(?:what\s+constitutes|scope\s+of)\s+(.+?)\s*\??$', re.I)

# 5) Raw statute lookup: "text of section 379 of ipc_1860"
STATUTE_RE = re.compile(
    r'(?:text|show)\s+of\s+section\s+(\d+)\s*(?:of\s*([\w_]+))?\s*\??$',
    re.I
)

# 6) Bail: checked BEFORE procedure to capture "procedure for bail in X"
BAIL_RE = re.compile(r'\bbail\b', re.I)

# 7) Procedure: "how to X", "procedure for X", "process of X"
PROCEDURE_RE = re.compile(r'(?:how\s+to|procedure\s+for|process\s+of)\s+(.+?)\s*\??$', re.I)


def parse_intent(question: str) -> tuple:
    """
    Return a 2-tuple (intent, topic).

    intent ∈ {
      "punishment",      # standard max-penalty lookup
      "penalty_min",     # minimum punishment
      "penalty_max",     # maximum punishment
      "penalty_range",   # both min & max
      "definition",      # legal definition  ("definition of X")
      "offence_scope",   # what constitutes / offence-scope
      "statute_text",    # raw text of a given section
      "procedure",       # how to file / procedure for X
      "bail",            # bail conditions / non-bailable bail
      "rag",             # free-form statutory RAG lookup (fallback)
    }

    topic is the normalised phrase extracted from the query,
    or "code:section" for statute_text.
    """
    q = question.strip()

    # 1) minimum punishment?
    m = MIN_PEN_RE.search(q)
    if m:
        return "penalty_min", m.group(1).strip()

    # 2) maximum punishment?
    m = MAX_PEN_RE.search(q)
    if m:
        return "penalty_max", m.group(1).strip()

    # 3) penalty range?
    m = PEN_RANGE_RE.search(q)
    if m:
        return "penalty_range", m.group(1).strip()

    # 4) standard punishment for X?
    m = PUN_RE.search(q)
    if m:
        return "punishment", m.group(1).strip()

    # 5) definition of X?
    m = DEF_RE.search(q)
    if m:
        return "definition", m.group(1).strip()

    # 6) offence-scope / elements
    m = SCOPE_RE.search(q)
    if m:
        return "offence_scope", m.group(1).strip()

    # 7) statute-text lookup
    m = STATUTE_RE.search(q)
    if m:
        section = m.group(1)
        code    = m.group(2) or ""
        topic   = f"{code}:{section}" if code else section
        return "statute_text", topic

    # 8) bail — ANY query containing "bail" (covers "procedure for bail in X")
    if BAIL_RE.search(q):
        return "bail", ""

    # 9) procedure
    m = PROCEDURE_RE.search(q)
    if m:
        return "procedure", m.group(1).strip()

    # 10) fallback to semantic RAG
    return "rag", ""


# ─── Supported intents (for documentation / API) ─────────────────────────────
SUPPORTED_INTENTS = [
    "punishment", "penalty_min", "penalty_max", "penalty_range",
    "definition", "offence_scope", "statute_text",
    "procedure", "bail", "rag",
]

INTENT_DESCRIPTIONS = {
    "punishment":    "Standard punishment/penalty lookup",
    "penalty_min":   "Minimum punishment/penalty lookup",
    "penalty_max":   "Maximum punishment/penalty lookup",
    "penalty_range": "Punishment/penalty range lookup",
    "definition":    "Legal definition lookup (requires 'definition of X')",
    "offence_scope": "Offence scope/elements lookup",
    "statute_text":  "Specific statute text lookup by section number",
    "procedure":     "Procedural information lookup",
    "bail":          "Bail conditions lookup",
    "rag":           "General legal information search (fallback)",
}
