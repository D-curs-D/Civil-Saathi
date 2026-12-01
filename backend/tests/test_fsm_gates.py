"""Tests for Deterministic FSM, 4-digit chunking, directory grounding, and readback gate."""

from app.core.fsm import DeterministicFSM
from app.core.schemas import Citation, FSMState, SessionState, WorkflowType


def _kyc_citation() -> list[Citation]:
    return [
        Citation(
            document_name="RBI Master Direction - KYC",
            clause_id="KYC-MD-Sec-38",
            effective_date="2025-11-06",
            score=0.91,
            excerpt="KYC updation is free of cost; self-declaration suffices when unchanged.",
        )
    ]


def test_fsm_kyc_happy_path_with_chunked_account_and_readback_gate():
    fsm = DeterministicFSM()
    session = SessionState(session_id="test-kyc-1")

    # 1. DIAGNOSE -> RIGHTS_EXPLAIN
    out = fsm.process_turn(session, "मेरा बैंक KYC अपडेट करना है", citations=_kyc_citation(), rag_top_score=0.91)
    assert out.session.state == FSMState.RIGHTS_EXPLAIN
    assert out.session.workflow == WorkflowType.BANK_KYC_UPDATE

    # 2. RIGHTS_EXPLAIN -> SLOT_FILL
    out = fsm.process_turn(session, "हाँ, आगे बढ़ो")
    assert out.session.state == FSMState.SLOT_FILL
    assert out.session.current_slot == "full_name"

    # 3. Fill slots one by one
    out = fsm.process_turn(session, "राम प्रकाश शर्मा")
    assert out.session.current_slot == "father_or_spouse_name"

    out = fsm.process_turn(session, "श्री मोहन लाल शर्मा")
    assert out.session.current_slot == "date_of_birth"

    out = fsm.process_turn(session, "15/08/1952")
    assert out.session.slots["senior_citizen_flag"] is True
    assert out.session.current_slot == "account_number"

    # 4-digit chunking for account_number
    out = fsm.process_turn(session, "1234")
    assert out.session.current_slot == "account_number"
    assert out.session.slot_chunk_buffer == ["1234"]

    out = fsm.process_turn(session, "5678")
    assert out.session.slot_chunk_buffer == ["1234", "5678"]

    out = fsm.process_turn(session, "9012")
    assert out.session.slots["account_number"] == "123456789012"
    assert out.session.current_slot == "ifsc_code"

    out = fsm.process_turn(session, "SBIN0000125")
    assert out.session.slots["bank_name"] == "State Bank of India"
    assert out.session.slots["branch_name"] == "Lucknow Main"
    assert out.session.current_slot == "mobile_number"

    out = fsm.process_turn(session, "9876543210")
    assert out.session.current_slot == "pincode"

    out = fsm.process_turn(session, "226001")
    assert out.session.slots["district"] == "Lucknow"
    assert out.session.slots["state"] == "Uttar Pradesh"
    assert out.session.current_slot == "id_type"

    out = fsm.process_turn(session, "Aadhaar")
    assert out.session.current_slot == "id_number_last4"

    out = fsm.process_turn(session, "4321")
    assert out.session.state == FSMState.READBACK_GATE
    assert out.session.readback_confirmed is False

    # 4. Single-field edit without restarting
    edit_out = fsm.edit_field(session, "mobile_number", "9123456789")
    assert edit_out.session.slots["mobile_number"] == "9123456789"
    assert edit_out.session.readback_confirmed is False
    assert edit_out.session.state == FSMState.READBACK_GATE

    # 5. Confirm readback -> GENERATE
    out = fsm.process_turn(session, "हाँ सही है")
    assert out.session.readback_confirmed is True
    assert out.session.state == FSMState.GENERATE


def test_fsm_two_failures_offer_fuzzy_candidates():
    fsm = DeterministicFSM()
    session = SessionState(session_id="test-fail-1", state=FSMState.SLOT_FILL, workflow=WorkflowType.BANK_KYC_UPDATE, current_slot="pincode")

    out1 = fsm.process_turn(session, "999999")
    assert out1.offer_helper_fallback is False

    out2 = fsm.process_turn(session, "888888")
    assert out2.offer_helper_fallback is True
    assert len(out2.candidates) > 0
