"""
Okapi BM25 lexical retrieval over the canonical indexed corpus.

Deterministic, local, no external search service.
Tokenisation is a simple alphanumeric lowercase splitter so results are
stable across platforms.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Iterable

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer (deterministic)."""
    return _TOKEN_RE.findall((text or "").lower())


@dataclass
class BM25Index:
    """
    Okapi BM25 index.

    score(q, d) = sum_t IDF(t) * (f*(k1+1)) / (f + k1*(1-b+b*|d|/avgdl))

    Default parameters: k1=1.5, b=0.75 (standard).
    """

    k1: float = 1.5
    b: float = 0.75
    doc_ids: list[str] = field(default_factory=list)
    codes: list[str] = field(default_factory=list)
    sections: list[str] = field(default_factory=list)
    titles: list[str] = field(default_factory=list)
    texts: list[str] = field(default_factory=list)
    doc_len: list[int] = field(default_factory=list)
    avgdl: float = 0.0
    # term -> list of (doc_idx, tf)
    postings: dict[str, list[tuple[int, int]]] = field(default_factory=dict)
    df: dict[str, int] = field(default_factory=dict)
    n_docs: int = 0

    @classmethod
    def build(
        cls,
        chunks: Iterable[dict],
        *,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> "BM25Index":
        idx = cls(k1=k1, b=b)
        postings: dict[str, dict[int, int]] = {}

        for chunk in chunks:
            text = chunk.get("text") or ""
            if not text.strip():
                continue
            doc_i = len(idx.doc_ids)
            idx.doc_ids.append(chunk.get("id") or chunk.get("chunk_id") or "")
            idx.codes.append(str(chunk.get("code", "")))
            idx.sections.append(str(chunk.get("section", "")))
            idx.titles.append(str(chunk.get("title", "")))
            idx.texts.append(text)

            # Index title + body for lexical recall
            tokens = tokenize(f"{chunk.get('title', '')} {text}")
            idx.doc_len.append(len(tokens))
            tf: dict[str, int] = {}
            for tok in tokens:
                tf[tok] = tf.get(tok, 0) + 1
            for tok, f in tf.items():
                postings.setdefault(tok, {})[doc_i] = f

        idx.n_docs = len(idx.doc_ids)
        idx.avgdl = (sum(idx.doc_len) / idx.n_docs) if idx.n_docs else 0.0
        idx.df = {t: len(docs) for t, docs in postings.items()}
        idx.postings = {
            t: sorted((i, f) for i, f in docs.items())
            for t, docs in postings.items()
        }
        return idx

    def idf(self, term: str) -> float:
        """Robertson-Sparck Jones IDF with +0.5 smoothing."""
        df = self.df.get(term, 0)
        # log(1 + (N - df + 0.5) / (df + 0.5))
        return math.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5))

    def score_query(self, query: str, top_k: int = 10) -> list[dict]:
        """Return top_k hits as dicts with bm25_score / bm25_rank / act / section / chunk_id."""
        q_tokens = tokenize(query)
        if not q_tokens or self.n_docs == 0:
            return []

        scores: dict[int, float] = {}
        k1, b, avgdl = self.k1, self.b, self.avgdl
        for term in set(q_tokens):
            posting = self.postings.get(term)
            if not posting:
                continue
            idf = self.idf(term)
            for doc_i, freq in posting:
                dl = self.doc_len[doc_i]
                denom = freq + k1 * (1.0 - b + b * dl / avgdl)
                scores[doc_i] = scores.get(doc_i, 0.0) + idf * (freq * (k1 + 1.0)) / denom

        ranked = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:top_k]
        out: list[dict] = []
        for rank, (doc_i, score) in enumerate(ranked, start=1):
            out.append({
                "code": self.codes[doc_i],
                "section": self.sections[doc_i],
                "title": self.titles[doc_i],
                "text": self.texts[doc_i],
                "chunk_id": self.doc_ids[doc_i],
                "source": "bm25",
                "bm25_score": float(score),
                "bm25_rank": rank,
                "score": float(score),
            })
        return out


# ─── Module-level lazy corpus index ───────────────────────────────────────────

_BM25_INDEX: BM25Index | None = None


def _chunks_from_chroma() -> list[dict]:
    """Load the indexed non-empty corpus from Chroma (canonical 14,146 vectors)."""
    from legal_ai.ingestion.indexer import load_vectorstore

    col = load_vectorstore()
    # Fetch all in batches
    total = col.count()
    chunks: list[dict] = []
    batch = 500
    offset = 0
    while offset < total:
        res = col.get(
            include=["documents", "metadatas"],
            limit=batch,
            offset=offset,
        )
        ids = res.get("ids") or []
        docs = res.get("documents") or []
        metas = res.get("metadatas") or []
        if not ids:
            break
        for i, doc, meta in zip(ids, docs, metas):
            meta = meta or {}
            chunks.append({
                "id": i,
                "code": meta.get("code", ""),
                "section": meta.get("section", ""),
                "title": meta.get("title", ""),
                "text": doc or "",
            })
        offset += len(ids)
    return chunks


def get_bm25_index(*, k1: float = 1.5, b: float = 0.75, force_rebuild: bool = False) -> BM25Index:
    """Return a process-wide BM25 index over the canonical Chroma corpus."""
    global _BM25_INDEX
    if _BM25_INDEX is None or force_rebuild:
        chunks = _chunks_from_chroma()
        _BM25_INDEX = BM25Index.build(chunks, k1=k1, b=b)
    return _BM25_INDEX


def retrieve_bm25(question: str, top_k: int = 10, *, k1: float = 1.5, b: float = 0.75) -> list[dict]:
    """Lexical BM25 retrieval. Returns list[dict] (not DataFrame)."""
    index = get_bm25_index(k1=k1, b=b)
    return index.score_query(question, top_k=top_k)
