"""Chunk & embed local RBI RB-IOS 2026 and KYC Master Direction rules into Qdrant."""

from dataclasses import dataclass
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


def compute_embedding(text: str, dim: int = EMBED_DIM) -> list[float]:
    """Deterministic CPU-only bag-of-words + bigram normalized embedding."""
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9\-]+|[\u0900-\u097f]+", text.lower())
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


def parse_rbi_markdown_files(rbi_dir: Optional[Path] = None) -> list[LegalChunk]:
    """Parse structured RBI markdown files into LegalChunk records."""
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
            body_lines: list[str] = []
            for line in lines[1:]:
                if line.startswith("clause_id:"):
                    clause_id = line.split(":", 1)[1].strip()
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
                )
            )
    return chunks


def ingest_to_qdrant(client=None, collection_name: Optional[str] = None) -> int:
    """Ingest all parsed RBI chunks into Qdrant (in-memory fallback if server unavailable)."""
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
            vector=compute_embedding(c.text),
            payload={
                "chunk_id": c.chunk_id,
                "document_name": c.document_name,
                "clause_id": c.clause_id,
                "effective_date": c.effective_date,
                "title": c.title,
                "text": c.text,
            },
        )
        for idx, c in enumerate(chunks)
    ]
    if points:
        client.upsert(collection_name=col, points=points)
    return len(points)
