"""Adversarial test suite covering dialects, Hinglish, ASR air-gap, 403 gate, safe refusal & TTL wipe."""

from datetime import datetime, timedelta
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_generate_document_blocked_403_until_readback_confirmed():
    # Create session
    res = client.post("/api/v1/session")
    assert res.status_code == 200
    sid = res.json()["session_id"]

    # Attempt to call /generate-document immediately -> MUST be 403 Forbidden
    gen_res = client.post("/api/v1/generate-document", json={"session_id": sid})
    assert gen_res.status_code == 403

    # Advance to DIAGNOSE -> RIGHTS_EXPLAIN
    t1 = client.post(
        "/api/v1/voice-turn",
        data={"session_id": sid, "input_mode": "standard", "text_override": "मेरा KYC अपडेट करना है"},
    )
    assert t1.status_code == 200
    assert t1.json()["state"] == "RIGHTS_EXPLAIN"

    # Still MUST be 403 Forbidden
    assert client.post("/api/v1/generate-document", json={"session_id": sid}).status_code == 403

    # Clean up
    del_res = client.delete(f"/api/v1/session/{sid}")
    assert del_res.status_code == 200
    assert client.get(f"/api/v1/session/{sid}").status_code == 404


def test_adversarial_safe_refusal_on_unverified_topic():
    sid = client.post("/api/v1/session").json()["session_id"]
    res = client.post(
        "/api/v1/voice-turn",
        data={
            "session_id": sid,
            "input_mode": "standard",
            "text_override": "Mujhe cryptocurrency bitcoin tax aur passport renewal ke baare mein batao",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["safe_refusal"] is True
    assert "14448" in body["prompt_hi"]
    assert body["state"] == "DIAGNOSE"


def test_adversarial_hinglish_wispr_diagnose_then_ai4bharat_pii_slot_fill():
    sid = client.post("/api/v1/session").json()["session_id"]

    # Long rambling Hinglish narrative in DIAGNOSE -> Wispr Flow
    t1 = client.post(
        "/api/v1/voice-turn",
        data={"session_id": sid, "input_mode": "long_narrative"},
        files={"audio": ("narr.wav", b"TEXT:Um matlab mera SBI nahi PNB account freeze ho gaya hai KYC ke liye", "audio/wav")},
    )
    assert t1.status_code == 200
    d1 = t1.json()
    assert d1["asr_engine"] == "wispr_flow"
    assert d1["state"] == "RIGHTS_EXPLAIN"

    # Confirm proceed -> SLOT_FILL
    t2 = client.post(
        "/api/v1/voice-turn",
        data={"session_id": sid, "input_mode": "standard", "text_override": "हाँ आगे बढ़ो"},
    )
    assert t2.json()["state"] == "SLOT_FILL"

    # Attacker/bug tries input_mode="long_narrative" during SLOT_FILL (full_name PII) -> MUST route to ai4bharat
    t3 = client.post(
        "/api/v1/voice-turn",
        data={"session_id": sid, "input_mode": "long_narrative"},
        files={"audio": ("name.wav", b"TEXT:Sita Devi", "audio/wav")},
    )
    assert t3.status_code == 200
    assert t3.json()["asr_engine"] == "ai4bharat"
    assert t3.json()["slots"]["full_name"] == "Sita Devi"


def test_end_to_end_rbios_premature_ombudsman_blocked_and_level1_generated():
    sid = client.post("/api/v1/session").json()["session_id"]

    # 1. Diagnose grievance
    client.post(
        "/api/v1/voice-turn",
        data={"session_id": sid, "input_mode": "standard", "text_override": "बैंक से पैसे कट गए, लोकपाल में शिकायत करनी है"},
    )
    # 2. Proceed
    client.post("/api/v1/voice-turn", data={"session_id": sid, "text_override": "हाँ"})

    # 3. Fill slots with prior_complaint_filed=Yes, no_reply, filed only 5 days ago
    five_days_ago = (datetime.now() - timedelta(days=5)).strftime("%d/%m/%Y")
    answers = [
        "Ramesh Kumar",
        "9876543210",
        "SBIN0000125",
        "123456789012",
        "226001",
        "हाँ",
        "no reply",
        five_days_ago,
        "5000",
        "Unauthorized ATM debit of Rs 5000 on my account.",
    ]
    last_resp = None
    for ans in answers:
        last_resp = client.post("/api/v1/voice-turn", data={"session_id": sid, "text_override": ans}).json()

    assert last_resp is not None
    assert last_resp["state"] == "READBACK_GATE"
    assert last_resp["rbios_admissible"] is False  # Premature Level-2 blocked!

    # Confirm readback
    conf = client.post("/api/v1/confirm-readback", json={"session_id": sid, "confirmed": True})
    assert conf.status_code == 200
    assert conf.json()["state"] == "GENERATE"

    # Generate document -> Level-1 Bank Complaint (not Level-2 Ombudsman)
    gen = client.post("/api/v1/generate-document", json={"session_id": sid})
    assert gen.status_code == 200
    gdata = gen.json()
    assert gdata["level"] == "LEVEL_1_BANK"
    assert "Branch Manager" in gdata["english_letter"]
    assert "14448" in gdata["checklist_hi"]

    # Download PDF
    dl = client.get(gdata["pdf_url"])
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
