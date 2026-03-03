# app/backend/intents.py
import re

# ─── Regex patterns for intent detection ────────────────────────────────────
# 1) Standard “punishment for X?”
PUN_RE = re.compile(r'punishment\s+for\s+(.+?)\s*\?$', re.I)

# 2) Minimum / maximum / range of penalty
MIN_PEN_RE   = re.compile(r'(?:minimum|least)\s+(?:punishment|penalty)\s+for\s+(.+?)\s*\?$', re.I)
MAX_PEN_RE   = re.compile(r'(?:maximum|greatest)\s+(?:punishment|penalty)\s+for\s+(.+?)\s*\?$', re.I)
PEN_RANGE_RE = re.compile(r'(?:penalty|punishment)\s+range\s+for\s+(.+?)\s*\?$', re.I)

# 3) Definition “definition of X?”
DEF_RE = re.compile(r'(?:definition|define)\s+of\s+(.+?)\s*\?$', re.I)

# 4) Offence-scope: “what constitutes X?” or “scope of X?”
SCOPE_RE = re.compile(r'(?:what\s+constitutes|scope\s+of)\s+(.+?)\s*\?$', re.I)

# 5) Raw statute lookup: “text of section 379 of ipc_1860?”
STATUTE_RE = re.compile(
    r'(?:text|show)\s+of\s+section\s+(\d+)\s*(?:of\s*([\w_]+))?\s*\?$', 
    re.I
)

def parse_intent(question: str) -> tuple[str, str]:
    """
    Returns a 2-tuple (intent, topic).

    intent ∈ {
      "punishment",      # standard max-penalty lookup
      "penalty_min",     # minimum punishment
      "penalty_max",     # maximum punishment
      "penalty_range",   # both min & max
      "definition",      # legal definition
      "offence_scope",   # what constitutes/offence-scope
      "statute_text",    # raw text of a given section
      "rag"              # free-form statutory RAG lookup
    }

    topic is the normalized phrase or “code:section” for statute_text.
    """
    q = question.strip().lower()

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

    # 6) offence-scope / elements: “what constitutes X?”
    m = SCOPE_RE.search(q)
    if m:
        return "offence_scope", m.group(1).strip()

    # 7) statute-text lookup: “text of section 379 of ipc_1860?”
    m = STATUTE_RE.search(q)
    if m:
        section = m.group(1)
        code    = m.group(2) or ""
        topic   = f"{code}:{section}" if code else section
        return "statute_text", topic

    # 8) fallback to semantic RAG
    return "rag", ""
