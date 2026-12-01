"""Chunk & embed local RBI RB-IOS 2026 & KYC Master Direction rules into Qdrant + BM25 index."""

from collections import Counter
from dataclasses import dataclass, field
import hashlib
import math
from pathlib import Path
import re
from typing import Optional

from app.config import settings


EMBED_DIM = 256


@dataclass
class LegalChunk:
    chunk_id: str
    document_name: str
    clause_id: str
    effective_date: str
    title: str
    text: str
    keywords: list[str] = field(default_factory=list)


def tokenize_legal_text(text: str) -> list[str]:
    return re.findall(r"[a-z0-9\-]+|[\u0900-\u097f]+", text.lower())


def compute_embedding(text: str, dim: int = EMBED_DIM) -> list[float]:
    """Deterministic CPU-only bag-of-words + bigram normalized embedding."""
    vec = [0.0] * dim
    tokens = tokenize_legal_text(text)
    if not tokens:
        return vec
    for tok in tokens:
        h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest(), 16)
        vec[h % dim] += 1.0
    for i in range(len(tokens) - 1):
        bigram = f"{tokens[i]}_{tokens[i+1]}"
        h = int(hashlib.sha256(bigram.encode("utf-8")).hexdigest(), 16)
        vec[h % dim] += 0.5
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def compute_bm25_scores(query: str, chunks: list[LegalChunk], k1: float = 1.5, b: float = 0.75) -> list[float]:
    """Deterministic BM25 lexical relevance scores across LegalChunks."""
    if not chunks:
        return []
    q_tokens = tokenize_legal_text(query)
    if not q_tokens:
        return [0.0] * len(chunks)

    docs_tokens = [tokenize_legal_text(f"{c.clause_id} {' '.join(c.keywords)} {c.text}") for c in chunks]
    avg_dl = sum(len(dt) for dt in docs_tokens) / max(1, len(docs_tokens))
    df: Counter[str] = Counter()
    for dt in docs_tokens:
        for tok in set(dt):
            df[tok] += 1

    n_docs = len(chunks)
    raw_scores: list[float] = []
    for dt in docs_tokens:
        tf = Counter(dt)
        dl = len(dt)
        score = 0.0
        for qt in q_tokens:
            if qt not in tf:
                continue
            idf = math.log(1.0 + (n_docs - df[qt] + 0.5) / (df[qt] + 0.5))
            freq = tf[qt]
            denom = freq + k1 * (1.0 - b + b * dl / max(1.0, avg_dl))
            score += idf * (freq * (k1 + 1.0)) / max(1e-9, denom)
        raw_scores.append(score)

    max_s = max(raw_scores) if raw_scores else 0.0
    if max_s <= 0.0:
        return [0.0] * len(chunks)
    return [min(1.0, s / max_s) for s in raw_scores]


def parse_rbi_markdown_files(rbi_dir: Optional[Path] = None) -> list[LegalChunk]:
    """Parse structured RBI markdown files by clause boundary."""
    base = rbi_dir or (settings.DATA_DIR / "rbi_pdfs")
    chunks: list[LegalChunk] = []
    if not base.exists():
        return chunks

    for md_path in sorted(base.glob("*.md")):
        raw = md_path.read_text(encoding="utf-8")
        doc_match = re.search(r"^document_name:\s*(.+)$", raw, re.MULTILINE)
        eff_match = re.search(r"^effective_date:\s*(.+)$", raw, re.MULTILINE)
        doc_name = doc_match.group(1).strip() if doc_match else md_path.stem
        eff_date = eff_match.group(1).strip() if eff_match else "2026-01-01"

        sections = re.split(r"^##\s+", raw, flags=re.MULTILINE)[1:]
        for idx, sec in enumerate(sections):
            lines = sec.strip().splitlines()
            if not lines:
                continue
            title = lines[0].strip()
            clause_id = f"{md_path.stem}-{idx+1}"
            keywords: list[str] = []
            body_lines: list[str] = []
            for line in lines[1:]:
                if line.startswith("clause_id:"):
                    clause_id = line.split(":", 1)[1].strip()
                elif line.startswith("keywords:"):
                    raw_kw = line.split(":", 1)[1]
                    keywords = [k.strip() for k in raw_kw.split(",") if k.strip()]
                else:
                    body_lines.append(line)
            body = "\n".join(body_lines).strip()
            chunks.append(
                LegalChunk(
                    chunk_id=clause_id,
                    document_name=doc_name,
                    clause_id=clause_id,
                    effective_date=eff_date,
                    title=title,
                    text=f"{title}\n{body}",
                    keywords=keywords,
                )
            )
    return chunks


def ingest_to_qdrant(client=None, collection_name: Optional[str] = None) -> int:
    """Ingest all parsed RBI clauses into Qdrant (in-memory fallback if server unavailable)."""
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, PointStruct, VectorParams

    col = collection_name or settings.QDRANT_COLLECTION
    if client is None:
        try:
            client = QdrantClient(url=settings.QDRANT_URL, timeout=2.0)
            client.get_collections()
        except Exception:
            client = QdrantClient(":memory:")

    chunks = parse_rbi_markdown_files()
    if not client.collection_exists(col):
        client.create_collection(
            collection_name=col,
            vectors_config=VectorParams(size=EMBED_DIM, distance=Distance.COSINE),
        )

    points = [
        PointStruct(
            id=idx + 1,
            vector=compute_embedding(f"{c.clause_id} {' '.join(c.keywords)} {c.text}"),
            payload={
                "chunk_id": c.chunk_id,
                "document_name": c.document_name,
                "clause_id": c.clause_id,
                "effective_date": c.effective_date,
                "title": c.title,
                "keywords": c.keywords,
                "text": c.text,
            },
        )
        for idx, c in enumerate(chunks)
    ]
    if points:
        client.upsert(collection_name=col, points=points)
    return len(points)
