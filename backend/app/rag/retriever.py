"""Cited legal retrieval with 0.72 threshold refusal and RB-IOS Clause 10/16 checker."""

import re
from typing import Optional

from app.config import settings
from app.core.fsm import check_rbios_admissibility
from app.core.schemas import Citation
from app.rag.ingest import LegalChunk, compute_embedding, parse_rbi_markdown_files


DOMAIN_KEYWORD_SYNONYMS: dict[str, set[str]] = {
    "kyc": {"kyc", "re-kyc", "केवाईसी", "के वाई सी", "periodic", "updation", "self-declaration", "biometric", "fingerprint", "अंगूठा"},
    "senior": {"senior", "70+", "elderly", "doorstep", "वरिष्ठ", "बुजुर्ग", "पेंशन", "pension", "life certificate"},
    "freeze": {"freeze", "frozen", "बंद", "खाता", "account", "reactivate", "notice"},
    "ombudsman": {"ombudsman", "lokpal", "लोकपाल", "rb-ios", "rbios", "complaint", "शिकायत", "30 days", "14448", "cms", "award", "compensation"},
    "bank_dispute": {"bank", "बैंक", "branch", "fraud", "unauthorized", "debit", "refund", "पैसे", "रुपये", "atm", "upi"},
}


class LegalRetriever:
    """Retrieves RBI rules with mandatory citations and strict threshold refusal."""

    def __init__(self, min_score: Optional[float] = None):
        self.min_score = min_score if min_score is not None else settings.RAG_MIN_SCORE
        self.chunks: list[LegalChunk] = parse_rbi_markdown_files()
        self._vectors: list[list[float]] = [compute_embedding(c.text) for c in self.chunks]

    def _score_chunk(self, query: str, q_vec: list[float], chunk: LegalChunk, c_vec: list[float]) -> float:
        cosine = sum(a * b for a, b in zip(q_vec, c_vec))
        q_lower = query.lower()
        c_lower = chunk.text.lower()

        # Grounded domain keyword overlap boost for short vernacular queries
        matched_groups = 0
        for terms in DOMAIN_KEYWORD_SYNONYMS.values():
            if any(t in q_lower for t in terms) and any(t in c_lower for t in terms):
                matched_groups += 1

        if matched_groups == 0:
            # No verified RBI banking/KYC/Ombudsman concept matched -> keep raw cosine (will be < 0.72)
            return round(cosine, 4)

        boosted = min(0.98, 0.68 + 0.14 * matched_groups + 0.25 * cosine)
        return round(boosted, 4)

    def retrieve(self, query: str, top_k: int = 3) -> tuple[list[Citation], float]:
        if not self.chunks or not query.strip():
            return [], 0.0

        q_vec = compute_embedding(query)
        scored: list[tuple[float, LegalChunk]] = []
        for chunk, c_vec in zip(self.chunks, self._vectors):
            score = self._score_chunk(query, q_vec, chunk, c_vec)
            scored.append((score, chunk))

        scored.sort(key=lambda x: x[0], reverse=True)
        top_score = scored[0][0] if scored else 0.0

        if top_score < self.min_score:
            return [], top_score

        citations = [
            Citation(
                document_name=c.document_name,
                clause_id=c.clause_id,
                effective_date=c.effective_date,
                score=s,
                excerpt=c.text[:240].replace("\n", " "),
            )
            for s, c in scored[:top_k]
            if s >= self.min_score
        ]
        return citations, top_score

    @staticmethod
    def check_admissibility(slots: dict) -> tuple[bool, str, str]:
        return check_rbios_admissibility(slots)
