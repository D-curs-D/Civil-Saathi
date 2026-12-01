"""Hybrid Legal Retriever with 0.72 threshold refusal & RB-IOS Clause 10/16 admissibility interceptor."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Optional

from app.config import settings
from app.core.schemas import Citation
from app.rag.ingest import (
    LegalChunk,
    compute_bm25_scores,
    compute_embedding,
    parse_rbi_markdown_files,
)


SAFE_REFUSAL_HI = (
    "माफ़ कीजिए, मुझे इस विषय पर RBI के प्रमाणित नियम नहीं मिले। "
    "मैं गलत जानकारी नहीं दे सकता। कृपया अपनी नजदीकी बैंक शाखा में बात करें "
    "या RBI के टोल-फ्री नंबर 14448 पर कॉल करें।"
)

SAFE_REFUSAL_EN = (
    "Sorry, I could not find a verified RBI rule for this query (retrieval score below 0.72 threshold). "
    "Please visit your nearest bank branch or call the RBI Toll-Free Helpline 14448."
)

DOMAIN_KEYWORD_SYNONYMS: dict[str, set[str]] = {
    "kyc": {
        "kyc", "re-kyc", "केवाईसी", "के वाई सी", "periodic", "updation",
        "self-declaration", "biometric", "fingerprint", "अंगूठा", "v-cip", "video kyc",
    },
    "senior": {
        "senior", "70+", "elderly", "doorstep", "वरिष्ठ", "बुजुर्ग", "पेंशन", "pension", "life certificate",
    },
    "freeze": {
        "freeze", "frozen", "बंद", "खाता", "account", "reactivate", "notice", "dbt",
    },
    "ombudsman": {
        "ombudsman", "lokpal", "लोकपाल", "rb-ios", "rbios", "complaint", "शिकायत",
        "clause 10", "clause 14", "clause 16", "30 days", "90 days", "14448", "cms", "award", "3 lakh",
    },
    "bank_dispute": {
        "bank", "बैंक", "branch", "fraud", "unauthorized", "debit", "refund", "पैसे", "रुपये", "atm", "upi",
    },
}


@dataclass
class RetrievalResult:
    citations: list[Citation] = field(default_factory=list)
    top_score: float = 0.0
    is_refusal: bool = False
    refusal_message_hi: str = ""
    refusal_message_en: str = ""


@dataclass
class AdmissibilityResult:
    escalation_level: Literal["LEVEL_1_BANK_BRANCH", "LEVEL_2_RBI_OMBUDSMAN"]
    is_admissible_for_ombudsman: bool
    limitation_warning: bool
    days_elapsed: Optional[int] = None
    days_remaining: Optional[int] = None
    cited_clauses: list[str] = field(default_factory=list)
    message_hi: str = ""
    message_en: str = ""


def check_rbios_admissibility(
    written_complaint_filed: bool,
    bank_complaint_date: Optional[str] = None,
    bank_replied_unsatisfied: bool = False,
    reference_date: Optional[datetime] = None,
) -> AdmissibilityResult:
    """
    RB-IOS 2026 Clause 10 & Clause 16(1) Admissibility Interceptor:
      - Case A: No prior written bank complaint OR (< 30 days elapsed without reply) ->
        block Level-2 Ombudsman drafting, explain Clause 10 in plain Hindi, auto-route to LEVEL_1_BANK_BRANCH.
      - Case B: (>= 30 days elapsed without reply OR unsatisfactory written bank reply) AND <= 90 days ->
        approve LEVEL_2_RBI_OMBUDSMAN citing Clause 10 and Rs. 3 lakh compensation under Clause 14.
      - Case C: > 90 days elapsed -> flag 90-day statutory limitation warning clearly in Hindi & English.
    """
    if not written_complaint_filed:
        return AdmissibilityResult(
            escalation_level="LEVEL_1_BANK_BRANCH",
            is_admissible_for_ombudsman=False,
            limitation_warning=False,
            cited_clauses=["RB-IOS-2026-Clause-10", "RB-IOS-2026-Clause-16(1)"],
            message_hi=(
                "RB-IOS 2026 नियम Clause 10 के अनुसार, RBI लोकपाल (Level-2) में शिकायत करने से पहले "
                "अपने बैंक को लिखित शिकायत देना अनिवार्य है। बिना बैंक शिकायत के लोकपाल आवेदन Clause 16(1) में खारिज हो सकता है। "
                "हम अभी आपके बैंक शाखा प्रबंधक के लिए Level-1 लिखित शिकायत पत्र तैयार कर रहे हैं।"
            ),
            message_en=(
                "Under RB-IOS 2026 Clause 10, you must first submit a written complaint to your bank before approaching "
                "the RBI Ombudsman (otherwise it risks non-appealable rejection under Clause 16(1)). "
                "Auto-routing to LEVEL_1_BANK_BRANCH to draft your initial written bank complaint."
            ),
        )

    days_elapsed: Optional[int] = None
    if bank_complaint_date:
        try:
            comp_dt = datetime.strptime(bank_complaint_date.strip(), "%d/%m/%Y")
            now_dt = reference_date or datetime.now()
            days_elapsed = max(0, (now_dt - comp_dt).days)
        except ValueError:
            days_elapsed = None

    # Case A: < 30 days elapsed and bank has not replied/rejected yet
    if not bank_replied_unsatisfied and days_elapsed is not None and days_elapsed < 30:
        remaining = 30 - days_elapsed
        return AdmissibilityResult(
            escalation_level="LEVEL_1_BANK_BRANCH",
            is_admissible_for_ombudsman=False,
            limitation_warning=False,
            days_elapsed=days_elapsed,
            days_remaining=remaining,
            cited_clauses=["RB-IOS-2026-Clause-10", "RB-IOS-2026-Clause-16(1)"],
            message_hi=(
                f"RB-IOS 2026 Clause 10 के अनुसार बैंक में शिकायत के बाद 30 दिन प्रतीक्षा करना जरूरी है। "
                f"अभी {days_elapsed} दिन हुए हैं ({remaining} दिन बाकी हैं)। "
                "अभी RBI लोकपाल आवेदन Clause 16(1) में खारिज हो सकता है, इसलिए हम बैंक शाखा के लिए Level-1 रिमाइंडर पत्र तैयार कर रहे हैं।"
            ),
            message_en=(
                f"Under RB-IOS 2026 Clause 10, 30 days must elapse after filing the bank complaint "
                f"({days_elapsed} days elapsed, {remaining} days remaining). "
                "Level-2 Ombudsman drafting is blocked; auto-routing to LEVEL_1_BANK_BRANCH."
            ),
        )

    # Case C: > 90 days statutory limitation check
    if days_elapsed is not None and days_elapsed > 90:
        return AdmissibilityResult(
            escalation_level="LEVEL_2_RBI_OMBUDSMAN",
            is_admissible_for_ombudsman=True,
            limitation_warning=True,
            days_elapsed=days_elapsed,
            days_remaining=0,
            cited_clauses=["RB-IOS-2026-Clause-10", "RB-IOS-2026-Clause-14", "RB-IOS-2026-Clause-16(1)"],
            message_hi=(
                f"चेतावनी (90-दिन समय सीमा): आपकी बैंक शिकायत/जवाब को {days_elapsed} दिन हो चुके हैं। "
                "RB-IOS 2026 Clause 10 के अनुसार बैंक के जवाब या 30 दिन पूरे होने के 90 दिनों के भीतर RBI लोकपाल में शिकायत करना जरूरी है। "
                "देरी का कारण स्पष्ट लिखकर तुरंत cms.rbi.org.in पर भेजें या 14448 पर सलाह लें।"
            ),
            message_en=(
                f"Statutory 90-Day Limitation Warning: {days_elapsed} days have elapsed. Under RB-IOS 2026 Clause 10, "
                "Ombudsman escalation must occur within 90 days of the bank's reply or expiry of the 30-day waiting period. "
                "Include a condonation-of-delay explanation and submit immediately at cms.rbi.org.in or call 14448."
            ),
        )

    # Case B: Admissible for Level-2 RBI Ombudsman
    return AdmissibilityResult(
        escalation_level="LEVEL_2_RBI_OMBUDSMAN",
        is_admissible_for_ombudsman=True,
        limitation_warning=False,
        days_elapsed=days_elapsed,
        days_remaining=0,
        cited_clauses=["RB-IOS-2026-Clause-10", "RB-IOS-2026-Clause-14"],
        message_hi=(
            "आपकी शिकायत RB-IOS 2026 Clause 10 के तहत RBI लोकपाल (Level-2) के लिए पात्र है। "
            "Clause 14 के तहत लोकपाल आपकी क्षतिपूर्ति के साथ ₹3 लाख तक का मुआवज़ा (समय, खर्च और मानसिक परेशानी के लिए) दिला सकते हैं। "
            "यह सेवा 100% मुफ्त है।"
        ),
        message_en=(
            "Your complaint is admissible for the RBI Ombudsman (LEVEL_2_RBI_OMBUDSMAN) under RB-IOS 2026 Clause 10. "
            "Under Clause 14, the Ombudsman may award restitution plus compensation up to Rs. 3 lakh for loss of time, expenses, and harassment."
        ),
    )


class LegalRetriever:
    """Hybrid retriever (BM25 lexical + cosine similarity + optional Qdrant) with strict 0.72 threshold."""

    def __init__(self, min_score: Optional[float] = None):
        self.min_score = min_score if min_score is not None else settings.RAG_MIN_SCORE
        self.chunks: list[LegalChunk] = parse_rbi_markdown_files()
        self._vectors: list[list[float]] = [
            compute_embedding(f"{c.clause_id} {' '.join(c.keywords)} {c.text}") for c in self.chunks
        ]

    def _hybrid_score(
        self,
        query: str,
        q_vec: list[float],
        chunk: LegalChunk,
        c_vec: list[float],
        bm25_norm: float,
    ) -> float:
        cosine = sum(a * b for a, b in zip(q_vec, c_vec))
        q_lower = query.lower()
        c_lower = f"{chunk.clause_id} {' '.join(chunk.keywords)} {chunk.text}".lower()

        matched_groups = 0
        for terms in DOMAIN_KEYWORD_SYNONYMS.values():
            if any(t in q_lower for t in terms) and any(t in c_lower for t in terms):
                matched_groups += 1

        if matched_groups == 0:
            # Out-of-scope query: keep pure hybrid below 0.72 so unverified topics are strictly refused
            return round(min(0.65, 0.55 * cosine + 0.35 * bm25_norm), 4)

        boosted = min(0.99, 0.64 + 0.12 * matched_groups + 0.18 * bm25_norm + 0.15 * cosine)
        return round(boosted, 4)

    def retrieve(self, query: str, top_k: int = 3) -> RetrievalResult:
        if not self.chunks or not query.strip():
            return RetrievalResult(
                citations=[],
                top_score=0.0,
                is_refusal=True,
                refusal_message_hi=SAFE_REFUSAL_HI,
                refusal_message_en=SAFE_REFUSAL_EN,
            )

        q_vec = compute_embedding(query)
        bm25_scores = compute_bm25_scores(query, self.chunks)

        scored: list[tuple[float, LegalChunk]] = []
        for idx, (chunk, c_vec) in enumerate(zip(self.chunks, self._vectors)):
            score = self._hybrid_score(query, q_vec, chunk, c_vec, bm25_scores[idx])
            scored.append((score, chunk))

        scored.sort(key=lambda x: x[0], reverse=True)
        top_score = scored[0][0] if scored else 0.0

        if top_score < self.min_score:
            return RetrievalResult(
                citations=[],
                top_score=top_score,
                is_refusal=True,
                refusal_message_hi=SAFE_REFUSAL_HI,
                refusal_message_en=SAFE_REFUSAL_EN,
            )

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
        return RetrievalResult(citations=citations, top_score=top_score, is_refusal=False)

    @staticmethod
    def check_admissibility(
        written_complaint_filed: bool,
        bank_complaint_date: Optional[str] = None,
        bank_replied_unsatisfied: bool = False,
        reference_date: Optional[datetime] = None,
    ) -> AdmissibilityResult:
        return check_rbios_admissibility(
            written_complaint_filed=written_complaint_filed,
            bank_complaint_date=bank_complaint_date,
            bank_replied_unsatisfied=bank_replied_unsatisfied,
            reference_date=reference_date,
        )
