"""Phase 2 Verification Tests: Hybrid RAG, RB-IOS 2026 Clause 10/14/16, Unicode PDF & Grievance."""

from datetime import datetime, timedelta
from pathlib import Path
import fitz

from app.core.schemas import KYCUpdateForm, RBIOSGrievanceForm
from app.core.session_store import EphemeralSessionStore
from app.documents.grievance_gen import generate_grievance_package
from app.documents.pdf_filler import fill_kyc_pdf
from app.rag.ingest import ingest_to_qdrant
from app.rag.retriever import LegalRetriever, check_rbios_admissibility


def test_rag_ingest_and_cited_retrieval():
    from qdrant_client import QdrantClient

    client = QdrantClient(":memory:")
    count = ingest_to_qdrant(client=client, collection_name="test_rbi_v2")
    assert count >= 7

    retriever = LegalRetriever(min_score=0.72)
    res = retriever.retrieve("My bank account is frozen for re-KYC update, senior citizen doorstep")
    assert res.is_refusal is False
    assert res.top_score >= 0.72
    assert len(res.citations) >= 1
    assert res.citations[0].document_name
    assert res.citations[0].clause_id
    assert res.citations[0].effective_date


def test_out_of_scope_hindi_query_triggers_safe_refusal():
    retriever = LegalRetriever(min_score=0.72)
    res = retriever.retrieve("जमीन की रजिस्ट्री कैसे करवाएं")
    assert res.is_refusal is True
    assert res.top_score < 0.72
    assert res.citations == []
    assert "14448" in res.refusal_message_hi


def test_rbios_10_days_auto_downgrades_to_level1_bank_branch():
    ten_days_ago = (datetime.now() - timedelta(days=10)).strftime("%d/%m/%Y")
    res = check_rbios_admissibility(
        written_complaint_filed=True,
        bank_complaint_date=ten_days_ago,
        bank_replied_unsatisfied=False,
    )
    assert res.escalation_level == "LEVEL_1_BANK_BRANCH"
    assert res.is_admissible_for_ombudsman is False
    assert res.limitation_warning is False
    assert "RB-IOS-2026-Clause-10" in res.cited_clauses


def test_rbios_32_days_no_reply_approves_level2_ombudsman_with_clause_10():
    thirty_two_days_ago = (datetime.now() - timedelta(days=32)).strftime("%d/%m/%Y")
    res = check_rbios_admissibility(
        written_complaint_filed=True,
        bank_complaint_date=thirty_two_days_ago,
        bank_replied_unsatisfied=False,
    )
    assert res.escalation_level == "LEVEL_2_RBI_OMBUDSMAN"
    assert res.is_admissible_for_ombudsman is True
    assert res.limitation_warning is False
    assert "RB-IOS-2026-Clause-10" in res.cited_clauses
    assert "3 lakh" in res.message_en or "₹3 लाख" in res.message_hi


def test_rbios_95_days_rejected_triggers_90_day_limitation_warning():
    ninety_five_days_ago = (datetime.now() - timedelta(days=95)).strftime("%d/%m/%Y")
    res = check_rbios_admissibility(
        written_complaint_filed=True,
        bank_complaint_date=ninety_five_days_ago,
        bank_replied_unsatisfied=True,
    )
    assert res.limitation_warning is True
    assert "90" in res.message_hi
    assert "90" in res.message_en


def test_kyc_pdf_mixed_devanagari_english_flattened_and_non_editable():
    sid = "test-phase2-kyc-pdf"
    kyc_form = KYCUpdateForm(
        full_name="राम प्रकाश शर्मा (Ram Prakash Sharma)",
        father_or_spouse_name="श्री मोहन लाल शर्मा",
        date_of_birth="15/08/1952",
        account_number="123456789012",
        ifsc_code="SBIN0000125",
        bank_name="State Bank of India",
        branch_name="Lucknow Main",
        mobile_number="9876543210",
        pincode="226001",
        village_or_locality="हज़रतगंज (Hazratganj)",
        tehsil="लखनऊ",
        district="Lucknow",
        state="Uttar Pradesh",
        id_type="Aadhaar",
        id_number_last4="4321",
        senior_citizen_flag=True,
    )
    pdf_out = fill_kyc_pdf(kyc_form, session_id=sid)
    assert pdf_out.exists()
    assert "copilot_artifacts" in str(pdf_out)
    assert pdf_out.stat().st_size > 1000

    # Verify flattened PDF has zero editable AcroForm widgets remaining
    doc = fitz.open(str(pdf_out))
    total_widgets = sum(len(list(page.widgets())) for page in doc)
    extracted_text = "\n".join(page.get_text() for page in doc)
    doc.close()

    assert total_widgets == 0
    assert "123456789012" in extracted_text
    assert "SBIN0000125" in extracted_text
    assert "□" not in extracted_text

    # Verify session delete wipes copilot_artifacts/{session_id}
    store = EphemeralSessionStore(redis_url="")
    store.create_session(sid)
    assert store.delete_session(sid) is True
    assert not pdf_out.parent.exists()


def test_grievance_generator_level1_and_level2_with_tts_checklist(tmp_path: Path):
    grievance_form = RBIOSGrievanceForm(
        full_name="Sita Devi",
        mobile_number="9876543210",
        bank_name="Punjab National Bank",
        branch_name="Chowk Varanasi",
        ifsc_code="PUNB0047400",
        account_number="987654321012",
        pincode="221001",
        prior_complaint_filed=True,
        prior_complaint_date="01/09/2026",
        bank_reply_status="no_reply",
        disputed_amount_inr=5000.0,
        grievance_summary="Unauthorized ATM withdrawal of Rs 5000 not reversed after 30 days.",
    )
    pkg = generate_grievance_package(grievance_form, is_level2=True, output_dir=tmp_path / "grievance")
    assert pkg.escalation_level == "LEVEL_2_RBI_OMBUDSMAN"
    assert "Clause 14" in pkg.english_letter
    assert "3,00,000" in pkg.english_letter
    assert "आरबीआई लोकपाल" in pkg.hindi_summary_text
    assert "एक चार चार चार आठ" in pkg.checklist_tts_text
    assert pkg.pdf_path.exists()
