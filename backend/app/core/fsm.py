"""Deterministic Python Finite State Machine (FSM) governing all conversation turns."""

from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import Any, Optional

from app.core.schemas import Citation, FSMState, SessionState, WorkflowType
from app.core.validators import (
    format_digits_for_readback,
    get_directory_store,
    spell_name_for_readback,
    validate_account_chunk,
    validate_account_number,
    validate_dob,
    validate_ifsc,
    validate_last4,
    validate_mobile,
    validate_pincode,
)


SAFE_REFUSAL_HI = (
    "माफ़ कीजिए, मुझे इस विषय पर RBI के प्रमाणित नियम नहीं मिले। "
    "मैं गलत जानकारी नहीं दे सकता। कृपया अपनी नजदीकी बैंक शाखा में बात करें "
    "या RBI के टोल-फ्री नंबर 14448 पर कॉल करें।"
)

SAFE_REFUSAL_EN = (
    "Sorry, I could not find a verified RBI rule for this query (retrieval score below threshold). "
    "Please visit your nearest bank branch or call the RBI Toll-Free Helpline 14448."
)


SLOT_PROMPTS: dict[str, tuple[str, str]] = {
    "full_name": (
        "कृपया अपना पूरा नाम बताएं, जैसा आपके बैंक खाते में लिखा है।",
        "Please tell me your full name as written in your bank account.",
    ),
    "father_or_spouse_name": (
        "कृपया अपने पिता या पति/पत्नी का नाम बताएं।",
        "Please tell me your father's or spouse's name.",
    ),
    "date_of_birth": (
        "कृपया अपनी जन्म तिथि बताएं, जैसे 15/08/1955।",
        "Please tell me your date of birth in DD/MM/YYYY format, e.g. 15/08/1955.",
    ),
    "account_number": (
        "कृपया अपना बैंक खाता नंबर 4-4 अंकों में धीरे-धीरे बोलें, जैसे 1 2 3 4। पूरा होने पर 'पूरा हुआ' बोलें।",
        "Please speak your bank account number in 4-digit chunks, e.g. 1234. Say 'done' when finished.",
    ),
    "ifsc_code": (
        "कृपया अपनी बैंक शाखा का 11 अक्षरों वाला IFSC कोड बताएं, जैसे SBIN0000125।",
        "Please tell me your bank branch's 11-character IFSC code, e.g. SBIN0000125.",
    ),
    "mobile_number": (
        "कृपया अपना 10 अंकों का मोबाइल नंबर बताएं।",
        "Please tell me your 10-digit mobile number.",
    ),
    "pincode": (
        "कृपया अपने गाँव या मोहल्ले का 6 अंकों का PIN कोड बताएं, जैसे 226001।",
        "Please tell me your 6-digit area PIN code, e.g. 226001.",
    ),
    "id_type": (
        "आप कौन सा पहचान पत्र दे रहे हैं — Aadhaar, Voter ID, PAN, या Senior Citizen Card?",
        "Which ID document are you providing — Aadhaar, Voter ID, PAN, or Senior Citizen Card?",
    ),
    "id_number_last4": (
        "कृपया अपने पहचान पत्र के अंतिम 4 अंक बताएं।",
        "Please tell me the last 4 digits of your ID document.",
    ),
    "prior_complaint_filed": (
        "क्या आपने पहले अपने बैंक में लिखित या ऑनलाइन शिकायत दर्ज की है? कृपया 'हाँ' या 'नहीं' बोलें।",
        "Have you already filed a written or online complaint with your bank? Please say Yes or No.",
    ),
    "bank_reply_status": (
        "बैंक से क्या जवाब मिला — 'कोई जवाब नहीं', 'शिकायत खारिज', या 'संतोषजनक नहीं'?",
        "What was the bank's reply — 'no reply', 'rejected', or 'unsatisfactory'?",
    ),
    "prior_complaint_date": (
        "आपने बैंक में शिकायत किस तारीख को की थी? कृपया DD/MM/YYYY में बताएं, जैसे 01/10/2026।",
        "On what date did you file the complaint with the bank (DD/MM/YYYY)?",
    ),
    "disputed_amount_inr": (
        "यदि कोई धनराशि विवादित है, तो कृपया रुपये में बताएं (या 0 बोलें)।",
        "If any amount is disputed, please state the amount in rupees (or say 0).",
    ),
    "grievance_summary": (
        "कृपया अपनी शिकायत संक्षेप में बताएं कि बैंक ने क्या समस्या की है।",
        "Please briefly describe your grievance against the bank.",
    ),
}

KYC_SLOT_ORDER = [
    "full_name",
    "father_or_spouse_name",
    "date_of_birth",
    "account_number",
    "ifsc_code",
    "mobile_number",
    "pincode",
    "id_type",
    "id_number_last4",
]

RBIOS_SLOT_ORDER = [
    "full_name",
    "mobile_number",
    "ifsc_code",
    "account_number",
    "pincode",
    "prior_complaint_filed",
    "bank_reply_status",
    "prior_complaint_date",
    "disputed_amount_inr",
    "grievance_summary",
]

AFFIRMATIVE_RE = re.compile(
    r"(?:^|[\s,।!?.])(haan|ha|han|yes|ok|okay|theek|thik|confirm|sahi|bilkul|aage|proceed|हाँ|हां|जी|ठीक|सही|पुष्टि|आगे)(?:$|[\s,।!?.])",
    re.IGNORECASE,
)
NEGATIVE_RE = re.compile(
    r"(?:^|[\s,।!?.])(nahi|nahin|na|no|galat|badlo|edit|नहीं|ना|गलत|बदलो)(?:$|[\s,।!?.])",
    re.IGNORECASE,
)
DONE_RE = re.compile(
    r"(?:^|[\s,।!?.])(done|complete|finished|bas|pura|poora|पूरा|हो गया|बस)(?:$|[\s,।!?.])",
    re.IGNORECASE,
)


@dataclass
class FSMTurnOutput:
    session: SessionState
    prompt_hi: str
    prompt_en: str
    step_index: int
    total_steps: int
    safe_refusal: bool = False
    offer_helper_fallback: bool = False
    candidates: list[dict[str, Any]] = field(default_factory=list)
    readback_summary_hi: str = ""
    readback_summary_en: str = ""


def classify_workflow(text_en_or_hi: str) -> Optional[WorkflowType]:
    t = text_en_or_hi.lower()
    kyc_cues = ["kyc", "re-kyc", "केवाईसी", "के वाई सी", "senior citizen", "doorstep", "पेंशन", "life certificate", "अंगूठा"]
    grievance_cues = [
        "ombudsman",
        "lokpal",
        "लोकपाल",
        "complaint",
        "शिकायत",
        "rb-ios",
        "rbios",
        "fraud",
        "unauthorized",
        "debit",
        "refund",
        "freeze",
        "बंद",
        "पैसे कट",
        "खाता बंद",
    ]
    if any(c in t for c in kyc_cues) and not any(g in t for g in ["ombudsman", "lokpal", "लोकपाल", "शिकायत", "complaint", "refund", "पैसे कट"]):
        return WorkflowType.BANK_KYC_UPDATE
    if any(g in t for g in grievance_cues):
        return WorkflowType.RBIOS_GRIEVANCE
    if any(c in t for c in kyc_cues):
        return WorkflowType.BANK_KYC_UPDATE
    return None


def check_rbios_admissibility(slots: dict[str, Any], reference_date: Optional[datetime] = None) -> tuple[bool, str, str]:
    """
    Deterministic RB-IOS 2026 Clause 10 & Clause 16 admissibility checker.
    Returns (is_admissible_for_level2_ombudsman, reason_hi, reason_en).
    """
    prior_filed = bool(slots.get("prior_complaint_filed", False))
    reply_status = slots.get("bank_reply_status", "not_filed")
    complaint_date_str = slots.get("prior_complaint_date")

    if not prior_filed or reply_status == "not_filed":
        return (
            False,
            "RB-IOS नियम Clause 10 के अनुसार, सीधे RBI लोकपाल (Level-2) में जाने से पहले अपने बैंक को लिखित शिकायत देना अनिवार्य है। हम आपके लिए अभी बैंक शिकायत पत्र (Level-1) तैयार कर रहे हैं।",
            "Under RB-IOS Clause 10, you must first file a written complaint with your bank before escalating to the RBI Ombudsman. We will draft your Level-1 Bank Complaint.",
        )

    if reply_status in {"rejected", "unsatisfactory"}:
        return (
            True,
            "आपकी शिकायत RBI लोकपाल (Level-2) के लिए पात्र है क्योंकि बैंक ने शिकायत खारिज की है या जवाब संतोषजनक नहीं है।",
            "Your complaint is admissible for the RBI Ombudsman (Level-2) as the bank rejected it or gave an unsatisfactory reply.",
        )

    # reply_status == "no_reply" -> check 30-day wait
    if complaint_date_str:
        try:
            comp_dt = datetime.strptime(complaint_date_str, "%d/%m/%Y")
            now_dt = reference_date or datetime.now()
            days_elapsed = (now_dt - comp_dt).days
            if days_elapsed < 30:
                remaining = 30 - days_elapsed
                return (
                    False,
                    f"RB-IOS Clause 10 के अनुसार बैंक शिकायत के बाद 30 दिन प्रतीक्षा करना जरूरी है। अभी {days_elapsed} दिन हुए हैं ({remaining} दिन बाकी हैं)। अभी Level-1 रिमाइंडर/बैंक पत्र तैयार होगा।",
                    f"Under RB-IOS Clause 10, 30 days must elapse after the bank complaint ({days_elapsed} days elapsed, {remaining} days remaining). Level-2 Ombudsman escalation is blocked until 30 days pass.",
                )
        except ValueError:
            pass

    return (
        True,
        "बैंक शिकायत को 30 दिन से अधिक हो चुके हैं और कोई जवाब नहीं मिला है। आप RBI लोकपाल (Level-2) में शिकायत कर सकते हैं।",
        "Over 30 days have elapsed with no reply from the bank. Your complaint is admissible for the RBI Ombudsman (Level-2).",
    )


def _slot_order_for(workflow: WorkflowType) -> list[str]:
    return KYC_SLOT_ORDER if workflow == WorkflowType.BANK_KYC_UPDATE else RBIOS_SLOT_ORDER


def _next_unfilled_slot(session: SessionState) -> Optional[str]:
    if not session.workflow:
        return None
    for slot in _slot_order_for(session.workflow):
        if slot not in session.slots:
            if slot in {"bank_reply_status", "prior_complaint_date"} and session.slots.get("prior_complaint_filed") is False:
                continue
            return slot
    return None


def build_readback_summary(session: SessionState) -> tuple[str, str]:
    """Build slow, digit-by-digit and spelled-name read-back text in Hindi & English."""
    s = session.slots
    lines_hi = ["कृपया अपनी जानकारी ध्यान से सुनें और जांचें:"]
    lines_en = ["Please listen carefully and verify your details:"]

    if "full_name" in s:
        spelled = spell_name_for_readback(s["full_name"])
        lines_hi.append(f"नाम: {s['full_name']} ({spelled})।")
        lines_en.append(f"Name: {s['full_name']} ({spelled}).")
    if "father_or_spouse_name" in s:
        lines_hi.append(f"पिता/पति का नाम: {s['father_or_spouse_name']}।")
        lines_en.append(f"Father/Spouse: {s['father_or_spouse_name']}.")
    if "date_of_birth" in s:
        lines_hi.append(f"जन्म तिथि: {s['date_of_birth']}।")
        lines_en.append(f"Date of Birth: {s['date_of_birth']}.")
    if "account_number" in s:
        digits = format_digits_for_readback(s["account_number"])
        lines_hi.append(f"खाता संख्या: {digits}।")
        lines_en.append(f"Account Number: {digits}.")
    if "ifsc_code" in s:
        spelled_ifsc = " ".join(list(s["ifsc_code"]))
        lines_hi.append(f"IFSC कोड: {spelled_ifsc} ({s.get('bank_name', '')}, {s.get('branch_name', '')})।")
        lines_en.append(f"IFSC: {spelled_ifsc} ({s.get('bank_name', '')}, {s.get('branch_name', '')}).")
    if "mobile_number" in s:
        digits = format_digits_for_readback(s["mobile_number"])
        lines_hi.append(f"मोबाइल नंबर: {digits}।")
        lines_en.append(f"Mobile: {digits}.")
    if "pincode" in s:
        digits = format_digits_for_readback(s["pincode"])
        lines_hi.append(f"PIN कोड: {digits} ({s.get('district', '')}, {s.get('state', '')})।")
        lines_en.append(f"PIN Code: {digits} ({s.get('district', '')}, {s.get('state', '')}).")
    if "id_number_last4" in s:
        digits = format_digits_for_readback(s["id_number_last4"])
        lines_hi.append(f"पहचान पत्र ({s.get('id_type', 'ID')}) अंतिम 4 अंक: {digits}।")
        lines_en.append(f"ID ({s.get('id_type', 'ID')}) last 4 digits: {digits}.")

    lines_hi.append("क्या यह सभी जानकारी सही है? आगे बढ़ने के लिए 'हाँ सही है' बोलें, या किसी जानकारी को बदलने के लिए उसका नाम बोलें।")
    lines_en.append("Are all details correct? Say 'Yes, confirm' to generate your document, or say a field name to edit.")
    return " ".join(lines_hi), " ".join(lines_en)


def _validate_and_store_slot(session: SessionState, slot: str, value: str) -> tuple[bool, str, str, list[dict[str, Any]]]:
    """Validate a single slot value and update session.slots. Returns (ok, err_hi, err_en, candidates)."""
    dir_store = get_directory_store()

    if slot in {"full_name", "father_or_spouse_name"}:
        cleaned = value.strip()
        if len(cleaned) < 2:
            return False, "कृपया कम से कम 2 अक्षरों का सही नाम बताएं।", "Please provide a valid name (at least 2 characters).", []
        session.slots[slot] = cleaned
        return True, "", "", []

    if slot == "date_of_birth":
        res = validate_dob(value)
        if not res.valid:
            return False, res.error_hi, res.error_en, []
        session.slots[slot] = res.normalized_value
        session.slots["senior_citizen_flag"] = res.metadata.get("is_senior_citizen", False)
        return True, "", "", []

    if slot == "account_number":
        # Support either full 9-18 digit entry or 4-digit chunked accumulation
        digits_only = re.sub(r"\D", "", value)
        if DONE_RE.search(value) and session.slot_chunk_buffer:
            combined = "".join(session.slot_chunk_buffer)
            full_res = validate_account_number(combined)
            if not full_res.valid:
                session.slot_chunk_buffer = []
                return False, full_res.error_hi, full_res.error_en, []
            session.slots[slot] = full_res.normalized_value
            session.slot_chunk_buffer = []
            return True, "", "", []

        if 9 <= len(digits_only) <= 18 and not session.slot_chunk_buffer:
            session.slots[slot] = digits_only
            return True, "", "", []

        chunk_res = validate_account_chunk(value)
        if not chunk_res.valid:
            return False, chunk_res.error_hi, chunk_res.error_en, []
        session.slot_chunk_buffer.append(chunk_res.normalized_value)
        combined = "".join(session.slot_chunk_buffer)
        if len(combined) >= 12:
            # Auto-complete if 12+ digits collected, or prompt if user wants more
            full_res = validate_account_number(combined)
            if full_res.valid:
                session.slots[slot] = full_res.normalized_value
                session.slot_chunk_buffer = []
                return True, "", "", []
        # Ask for next 4-digit chunk
        return (
            False,
            f"अब तक {format_digits_for_readback(combined)} दर्ज हुआ है। अगले 4 अंक बोलें, या पूरा होने पर 'पूरा हुआ' बोलें।",
            f"Recorded {combined} so far. Speak the next 4 digits, or say 'done' if complete.",
            [],
        )

    if slot == "ifsc_code":
        res = validate_ifsc(value, dir_store)
        if not res.valid:
            return False, res.error_hi, res.error_en, res.candidates
        session.slots[slot] = res.normalized_value
        session.slots["bank_name"] = res.metadata.get("bank", "")
        session.slots["branch_name"] = res.metadata.get("branch", "")
        return True, "", "", []

    if slot == "mobile_number":
        res = validate_mobile(value)
        if not res.valid:
            return False, res.error_hi, res.error_en, []
        session.slots[slot] = res.normalized_value
        return True, "", "", []

    if slot == "pincode":
        res = validate_pincode(value, dir_store)
        if not res.valid:
            return False, res.error_hi, res.error_en, res.candidates
        session.slots[slot] = res.normalized_value
        session.slots["village_or_locality"] = res.metadata.get("village_or_locality", "")
        session.slots["tehsil"] = res.metadata.get("tehsil", "")
        session.slots["district"] = res.metadata.get("district", "")
        session.slots["state"] = res.metadata.get("state", "")
        return True, "", "", []

    if slot == "id_type":
        v = value.lower()
        if "voter" in v or "मतदाता" in v:
            session.slots[slot] = "Voter ID"
        elif "pan" in v or "पैन" in v:
            session.slots[slot] = "PAN"
        elif "senior" in v or "वरिष्ठ" in v:
            session.slots[slot] = "Senior Citizen Card"
        else:
            session.slots[slot] = "Aadhaar"
        return True, "", "", []

    if slot == "id_number_last4":
        res = validate_last4(value)
        if not res.valid:
            return False, res.error_hi, res.error_en, []
        session.slots[slot] = res.normalized_value
        return True, "", "", []

    if slot == "prior_complaint_filed":
        if AFFIRMATIVE_RE.search(value):
            session.slots[slot] = True
            return True, "", "", []
        if NEGATIVE_RE.search(value):
            session.slots[slot] = False
            session.slots["bank_reply_status"] = "not_filed"
            return True, "", "", []
        return False, "कृपया 'हाँ' या 'नहीं' में उत्तर दें।", "Please answer Yes or No.", []

    if slot == "bank_reply_status":
        v = value.lower()
        if "reject" in v or "खारिज" in v or "मना" in v:
            session.slots[slot] = "rejected"
        elif "unsatisf" in v or "संतोष" in v or "कम" in v:
            session.slots[slot] = "unsatisfactory"
        else:
            session.slots[slot] = "no_reply"
        return True, "", "", []

    if slot == "prior_complaint_date":
        res = validate_dob(value)
        if not res.valid:
            return False, "कृपया शिकायत की तारीख DD/MM/YYYY में बताएं, जैसे 01/10/2026।", "Please provide complaint date as DD/MM/YYYY.", []
        session.slots[slot] = res.normalized_value
        return True, "", "", []

    if slot == "disputed_amount_inr":
        nums = re.findall(r"\d+(?:\.\d+)?", value.replace(",", ""))
        session.slots[slot] = float(nums[0]) if nums else 0.0
        return True, "", "", []

    if slot == "grievance_summary":
        cleaned = value.strip()
        if len(cleaned) < 10:
            return False, "कृपया अपनी समस्या कम से कम 10 अक्षरों में विस्तार से बताएं।", "Please describe your grievance in at least 10 characters.", []
        session.slots[slot] = cleaned
        return True, "", "", []

    session.slots[slot] = value.strip()
    return True, "", "", []


class DeterministicFSM:
    """Finite State Machine: DIAGNOSE -> RIGHTS_EXPLAIN -> SLOT_FILL -> READBACK_GATE -> GENERATE."""

    def process_turn(
        self,
        session: SessionState,
        user_text: str,
        citations: Optional[list[Citation]] = None,
        rag_top_score: float = 1.0,
    ) -> FSMTurnOutput:
        text = user_text.strip()

        if session.state == FSMState.DIAGNOSE:
            workflow = classify_workflow(text)
            if workflow is None or rag_top_score < 0.72 or (citations is not None and len(citations) == 0):
                session.last_prompt_hi = SAFE_REFUSAL_HI
                session.last_prompt_en = SAFE_REFUSAL_EN
                return FSMTurnOutput(
                    session=session,
                    prompt_hi=SAFE_REFUSAL_HI,
                    prompt_en=SAFE_REFUSAL_EN,
                    step_index=1,
                    total_steps=5,
                    safe_refusal=True,
                )

            session.workflow = workflow
            session.citations = citations or []
            session.state = FSMState.RIGHTS_EXPLAIN

            cite_str = ", ".join(f"{c.document_name} ({c.clause_id})" for c in session.citations[:2])
            if workflow == WorkflowType.BANK_KYC_UPDATE:
                hi = (
                    f"RBI नियम ({cite_str}) के अनुसार KYC अपडेट कराना बिल्कुल मुफ्त है। "
                    "अगर आपके पते में बदलाव नहीं है तो सिर्फ स्व-घोषणा काफी है, और 70+ वरिष्ठ नागरिकों को डोरस्टेप सेवा का अधिकार है। "
                    "क्या हम आपका KYC अपडेट फॉर्म भरना शुरू करें? कृपया 'हाँ' बोलें।"
                )
                en = (
                    f"Under RBI rules ({cite_str}), KYC update is free of cost. "
                    "If details are unchanged, a self-declaration suffices, and senior citizens (70+) are entitled to doorstep service. "
                    "Shall we start filling your KYC Update Form? Please say Yes."
                )
            else:
                hi = (
                    f"RBI नियम ({cite_str}) के अनुसार बैंक सेवा में कमी या बिना सूचना खाता बंद होने पर आप मुफ्त शिकायत दर्ज कर सकते हैं। "
                    "ध्यान दें: RBI लोकपाल (Level-2) से पहले बैंक को लिखित शिकायत और 30 दिन का समय देना जरूरी है। "
                    "क्या हम आपकी शिकायत तैयार करना शुरू करें? कृपया 'हाँ' बोलें।"
                )
                en = (
                    f"Under RBI rules ({cite_str}), you can file a free complaint for service deficiency. "
                    "Note: Under RB-IOS Clause 10, a prior written bank complaint and 30-day wait are required before Ombudsman escalation. "
                    "Shall we start drafting your complaint? Please say Yes."
                )
            session.last_prompt_hi = hi
            session.last_prompt_en = en
            return FSMTurnOutput(session=session, prompt_hi=hi, prompt_en=en, step_index=2, total_steps=5)

        if session.state == FSMState.RIGHTS_EXPLAIN:
            if AFFIRMATIVE_RE.search(text):
                session.state = FSMState.SLOT_FILL
                first_slot = _next_unfilled_slot(session)
                session.current_slot = first_slot
                hi, en = SLOT_PROMPTS[first_slot]
                session.last_prompt_hi = hi
                session.last_prompt_en = en
                return FSMTurnOutput(session=session, prompt_hi=hi, prompt_en=en, step_index=3, total_steps=5)
            hi = "फॉर्म शुरू करने के लिए कृपया 'हाँ' बोलें, या अपनी समस्या दोबारा बताएं।"
            en = "Please say 'Yes' to begin filling the form, or restate your issue."
            session.last_prompt_hi = hi
            session.last_prompt_en = en
            return FSMTurnOutput(session=session, prompt_hi=hi, prompt_en=en, step_index=2, total_steps=5)

        if session.state == FSMState.SLOT_FILL:
            slot = session.current_slot or _next_unfilled_slot(session)
            if slot is None:
                session.state = FSMState.READBACK_GATE
                rb_hi, rb_en = build_readback_summary(session)
                return FSMTurnOutput(
                    session=session,
                    prompt_hi=rb_hi,
                    prompt_en=rb_en,
                    step_index=4,
                    total_steps=5,
                    readback_summary_hi=rb_hi,
                    readback_summary_en=rb_en,
                )

            ok, err_hi, err_en, candidates = _validate_and_store_slot(session, slot, text)
            if not ok:
                # Account chunking intermediate prompt is not a validation failure
                if slot == "account_number" and session.slot_chunk_buffer:
                    return FSMTurnOutput(
                        session=session,
                        prompt_hi=err_hi,
                        prompt_en=err_en,
                        step_index=3,
                        total_steps=5,
                    )
                fails = session.slot_failures.get(slot, 0) + 1
                session.slot_failures[slot] = fails
                offer_fallback = fails >= 2
                if offer_fallback:
                    err_hi += " आप नीचे दिए गए विकल्पों में से चुन सकते हैं या टाइप कर सकते हैं।"
                    err_en += " You can pick one of the suggestions below or tap to type."
                return FSMTurnOutput(
                    session=session,
                    prompt_hi=err_hi,
                    prompt_en=err_en,
                    step_index=3,
                    total_steps=5,
                    offer_helper_fallback=offer_fallback,
                    candidates=candidates,
                )

            # Validated! Reset failure counter for this slot
            session.slot_failures[slot] = 0
            next_slot = _next_unfilled_slot(session)
            session.current_slot = next_slot
            if next_slot is not None:
                hi, en = SLOT_PROMPTS[next_slot]
                session.last_prompt_hi = hi
                session.last_prompt_en = en
                return FSMTurnOutput(session=session, prompt_hi=hi, prompt_en=en, step_index=3, total_steps=5)

            # All slots filled! Check RB-IOS admissibility if grievance workflow
            if session.workflow == WorkflowType.RBIOS_GRIEVANCE:
                admissible, adm_hi, adm_en = check_rbios_admissibility(session.slots)
                session.rbios_admissible = admissible
                session.rbios_admissibility_reason = adm_en

            session.state = FSMState.READBACK_GATE
            rb_hi, rb_en = build_readback_summary(session)
            if session.workflow == WorkflowType.RBIOS_GRIEVANCE and session.rbios_admissible is False:
                _, adm_hi, adm_en = check_rbios_admissibility(session.slots)
                rb_hi = f"{adm_hi} {rb_hi}"
                rb_en = f"{adm_en} {rb_en}"
            session.last_prompt_hi = rb_hi
            session.last_prompt_en = rb_en
            return FSMTurnOutput(
                session=session,
                prompt_hi=rb_hi,
                prompt_en=rb_en,
                step_index=4,
                total_steps=5,
                readback_summary_hi=rb_hi,
                readback_summary_en=rb_en,
            )

        if session.state == FSMState.READBACK_GATE:
            if AFFIRMATIVE_RE.search(text) and not NEGATIVE_RE.search(text):
                session.readback_confirmed = True
                session.state = FSMState.GENERATE
                hi = "धन्यवाद! आपने सभी जानकारी की पुष्टि कर दी है। अब आपका दस्तावेज़ तैयार किया जा सकता है।"
                en = "Thank you! You have confirmed all details. Your document is now ready to be generated."
                session.last_prompt_hi = hi
                session.last_prompt_en = en
                return FSMTurnOutput(session=session, prompt_hi=hi, prompt_en=en, step_index=5, total_steps=5)

            hi = "यदि कोई जानकारी बदलनी है तो कार्ड में 'बदलें' दबाएं, या सही होने पर 'हाँ सही है' बोलें।"
            en = "Tap 'Edit' on any row to change a field, or say 'Yes, confirm' if all details are correct."
            return FSMTurnOutput(session=session, prompt_hi=hi, prompt_en=en, step_index=4, total_steps=5)

        # GENERATE state
        hi = "आपका दस्तावेज़ तैयार होने के लिए तैयार है। नीचे दिए बटन से डाउनलोड करें।"
        en = "Your document is ready for generation and download."
        return FSMTurnOutput(session=session, prompt_hi=hi, prompt_en=en, step_index=5, total_steps=5)

    def edit_field(self, session: SessionState, field_name: str, new_value: str) -> FSMTurnOutput:
        """Single-field edit without restarting the conversation. Resets readback_confirmed."""
        session.readback_confirmed = False
        if session.state == FSMState.GENERATE:
            session.state = FSMState.READBACK_GATE

        ok, err_hi, err_en, candidates = _validate_and_store_slot(session, field_name, new_value)
        if not ok:
            return FSMTurnOutput(
                session=session,
                prompt_hi=err_hi,
                prompt_en=err_en,
                step_index=4,
                total_steps=5,
                offer_helper_fallback=True,
                candidates=candidates,
            )

        if session.workflow == WorkflowType.RBIOS_GRIEVANCE:
            admissible, _, adm_en = check_rbios_admissibility(session.slots)
            session.rbios_admissible = admissible
            session.rbios_admissibility_reason = adm_en

        rb_hi, rb_en = build_readback_summary(session)
        return FSMTurnOutput(
            session=session,
            prompt_hi=rb_hi,
            prompt_en=rb_en,
            step_index=4,
            total_steps=5,
            readback_summary_hi=rb_hi,
            readback_summary_en=rb_en,
        )
