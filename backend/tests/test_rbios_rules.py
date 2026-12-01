"""Tests for Grounded Legal RAG, RB-IOS Clause 10/16 admissibility, and Document Generators."""

from datetime import datetime, timedelta
from pathlib import Path

from app.core.fsm import check_rbios_admissibility
from app.core.schemas import KYCUpdateForm, RBIOSGrievanceForm
from app.documents.grievance_gen import generate_grievance_package
from app.documents.pdf_filler import fill_kyc_pdf
from app.rag.ingest import ingest_to_qdrant
from app.rag.retriever import LegalRetriever


def test_rag_ingest_and_cited_retrieval():
    from qdrant_client import QdrantClient

    client = QdrantClient(":memory:")
    count = ingest_to_qdrant(client=client, collection_name="test_rbi")
    assert count >= 6

    retriever = LegalRetriever(min_score=0.72)
    citations, top_score = retriever.retrieve("My bank account is frozen for KYC update, senior citizen")
    assert top_score >= 0.72
    assert len(citations) >= 1
    assert citations[0].document_name
    assert citations[0].clause_id
    assert citations[0].effective_date


def test_rag_out_of_domain_triggers_threshold_refusal():
    retriever = LegalRetriever(min_score=0.72)
    citations, top_score = retriever.retrieve("How do I renew my international passport or file crypto tax?")
    assert top_score < 0.72
    assert citations == []


def test_rbios_clause_10_premature_ombudsman_blocked():
    # Case 1: No prior bank complaint
    adm1, _, _ = check_rbios_admissibility({"prior_complaint_filed": False, "bank_reply_status": "not_filed"})
    assert adm1 is False

    # Case 2: Prior complaint filed only 10 days ago with no reply -> blocked
    ten_days_ago = (datetime.now() - timedelta(days=10)).strftime("%d/%m/%Y")
    adm2, _, _ = check_rbios_admissibility(
        {"prior_complaint_filed": True, "bank_reply_status": "no_reply", "prior_complaint_date": ten_days_ago}
    )
    assert adm2 is False

    # Case 3: Prior complaint filed 35 days ago with no reply -> admissible
    thirty_five_days_ago = (datetime.now() - timedelta(days=35)).strftime("%d/%m/%Y")
    adm3, _, _ = check_rbios_admissibility(
        {"prior_complaint_filed": True, "bank_reply_status": "no_reply", "prior_complaint_date": thirty_five_days_ago}
    )
    assert adm3 is True

    # Case 4: Bank rejected complaint -> admissible immediately
    adm4, _, _ = check_rbios_admissibility(
        {"prior_complaint_filed": True, "bank_reply_status": "rejected"}
    )
    assert adm4 is True


def test_kyc_pdf_filler_and_grievance_generator(tmp_path: Path):
    kyc_form = KYCUpdateForm(
        full_name="Ram Prakash Sharma",
        father_or_spouse_name="Mohan Lal Sharma",
        date_of_birth="15/08/1952",
        account_number="123456789012",
        ifsc_code="SBIN0000125",
        bank_name="State Bank of India",
        branch_name="Lucknow Main",
        mobile_number="9876543210",
        pincode="226001",
        village_or_locality="Hazratganj",
        tehsil="Lucknow",
        district="Lucknow",
        state="Uttar Pradesh",
        id_type="Aadhaar",
        id_number_last4="4321",
        senior_citizen_flag=True,
    )
    pdf_out = fill_kyc_pdf(kyc_form, tmp_path / "kyc_filled.pdf")
    assert pdf_out.exists()
    assert pdf_out.stat().st_size > 1000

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
    assert pkg.level == "LEVEL_2_OMBUDSMAN"
    assert "Ombudsman" in pkg.english_letter
    assert "आरबीआई लोकपाल" in pkg.hindi_letter
    assert "14448" in pkg.checklist_hi
    assert pkg.pdf_path.exists()
