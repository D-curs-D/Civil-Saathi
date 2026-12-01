"""FastAPI application for Vernacular Voice-First Rights & Paperwork Copilot (V1)."""

import base64
from contextlib import asynccontextmanager
import json
from pathlib import Path
import time
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import settings
from app.core.fsm import DeterministicFSM, build_readback_summary
from app.core.schemas import FSMState, KYCUpdateForm, RBIOSGrievanceForm, SessionState, WorkflowType
from app.core.session_store import EphemeralSessionStore, get_session_store
from app.documents.grievance_gen import generate_grievance_package
from app.documents.pdf_filler import fill_kyc_pdf
from app.providers.ai4bharat import AI4BharatASR, AI4BharatTranslator, AI4BharatTTS
from app.providers.base import ASRProvider, LLMProvider, TranslationProvider, TTSProvider
from app.providers.mock_providers import (
    MockAI4BharatASR,
    MockIndicParlerTTS,
    MockIndicTrans2,
    MockLLMProvider,
    MockWisprFlowASR,
)
from app.providers.wispr_flow import WisprFlowASR
from app.rag.retriever import LegalRetriever
from app.speech.audio_prep import prepare_audio_16khz_mono
from app.speech.phonetic_repair import repair_transcript
from app.speech.router import DualASRRouter, InputMode, PII_SLOTS
from app.speech.tts_normalizer import normalize_for_tts


class ProviderBundle:
    def __init__(self, mode: str):
        if mode == "live":
            self.ai4bharat_asr: ASRProvider = AI4BharatASR()
            self.wispr_asr: ASRProvider = WisprFlowASR()
            self.translator: TranslationProvider = AI4BharatTranslator()
            self.tts: TTSProvider = AI4BharatTTS()
            self.llm: LLMProvider = MockLLMProvider()
        else:
            self.ai4bharat_asr = MockAI4BharatASR()
            self.wispr_asr = MockWisprFlowASR()
            self.translator = MockIndicTrans2()
            self.tts = MockIndicParlerTTS()
            self.llm = MockLLMProvider()
        self.router = DualASRRouter(self.ai4bharat_asr, self.wispr_asr)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.EPHEMERAL_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_PROVIDERS = ProviderBundle(settings.PROVIDER_MODE)
_FSM = DeterministicFSM()
_RETRIEVER = LegalRetriever()


def _store() -> EphemeralSessionStore:
    return get_session_store()


class EditFieldRequest(BaseModel):
    session_id: str
    field_name: str
    new_value: str


class ConfirmReadbackRequest(BaseModel):
    session_id: str
    confirmed: bool = True


class GenerateDocRequest(BaseModel):
    session_id: str


class ConsentLogRequest(BaseModel):
    consent_given: bool
    slot_type: str
    raw_transcript: str
    corrected_value: str


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "provider_mode": settings.PROVIDER_MODE,
        "target_lang": settings.TARGET_LANG,
        "ttl_seconds": settings.SESSION_TTL_SECONDS,
        "keys_configured": {
            "wispr_flow": bool(settings.WISPR_FLOW_API_KEY or settings.WISPR_FLOW_JWT_SECRET),
            "llm": bool(settings.LLM_API_KEY),
        },
    }


@app.post("/api/v1/session")
async def create_session():
    store = _store()
    session = store.create_session()
    welcome_hi = (
        "नमस्ते! मैं आपका बैंकिंग और नागरिक अधिकार सहायक हूँ। "
        "नीचे दिया बड़ा माइक बटन दबाएं और अपनी समस्या आराम से बताएं — जैसे बैंक KYC अपडेट या बैंक शिकायत।"
    )
    welcome_en = (
        "Namaste! I am your Banking & Civic Rights Copilot. "
        "Tap the large mic button below and explain your issue — such as Bank KYC update or a banking grievance."
    )
    session.last_prompt_hi = welcome_hi
    session.last_prompt_en = welcome_en
    store.save_session(session)

    norm_tts = normalize_for_tts(welcome_hi)
    tts_res = await _PROVIDERS.tts.synthesize(norm_tts, language=settings.TARGET_LANG, pace="slow")
    return {
        "session_id": session.session_id,
        "state": session.state,
        "ttl_seconds": store.get_ttl(session.session_id),
        "prompt_hi": welcome_hi,
        "prompt_en": welcome_en,
        "normalized_tts_text": norm_tts,
        "audio_base64": base64.b64encode(tts_res.audio_bytes).decode("ascii"),
    }


@app.get("/api/v1/session/{session_id}")
async def get_session(session_id: str):
    store = _store()
    session = store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found or expired (24h TTL).")
    return {
        "session": session.model_dump(),
        "ttl_seconds": store.get_ttl(session_id),
    }


@app.delete("/api/v1/session/{session_id}")
async def delete_session(session_id: str):
    store = _store()
    existed = store.delete_session(session_id)
    return {"deleted": existed, "session_id": session_id}


@app.post("/api/v1/voice-turn")
async def voice_turn(
    session_id: str = Form(...),
    input_mode: InputMode = Form("standard"),
    text_override: Optional[str] = Form(None),
    audio: Optional[UploadFile] = File(None),
):
    store = _store()
    session = store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found or expired.")

    asr_engine = "text_override"
    if text_override is not None and text_override.strip():
        raw_text = text_override.strip()
    elif audio is not None:
        raw_bytes = await audio.read()
        prepped = prepare_audio_16khz_mono(raw_bytes)
        asr_res = await _PROVIDERS.router.transcribe(
            audio_bytes=prepped.wav_bytes,
            state=session.state,
            input_mode=input_mode,
            current_slot=session.current_slot,
            language=settings.TARGET_LANG,
        )
        raw_text = asr_res.text
        asr_engine = asr_res.engine
    else:
        raise HTTPException(status_code=400, detail="Either audio file or text_override is required.")

    processed_text = raw_text
    citations = None
    top_score = 1.0

    if session.state == FSMState.DIAGNOSE:
        trans = await _PROVIDERS.translator.translate(raw_text, source_lang="hi", target_lang="en")
        rag_query = f"{raw_text} {trans.text}"
        ret_res = _RETRIEVER.retrieve(rag_query)
        citations = ret_res.citations
        top_score = ret_res.top_score
    elif session.state == FSMState.SLOT_FILL and session.current_slot:
        repair = await repair_transcript(
            llm=_PROVIDERS.llm,
            raw_transcript=raw_text,
            question_prompt=session.last_prompt_hi,
            slot_type=session.current_slot,
        )
        processed_text = repair.repaired_value

    turn_out = _FSM.process_turn(
        session=session,
        user_text=processed_text,
        citations=citations,
        rag_top_score=top_score,
    )
    store.save_session(turn_out.session)

    norm_tts = normalize_for_tts(turn_out.prompt_hi)
    tts_res = await _PROVIDERS.tts.synthesize(norm_tts, language=settings.TARGET_LANG, pace="slow")

    return {
        "session_id": session.session_id,
        "state": turn_out.session.state,
        "workflow": turn_out.session.workflow,
        "asr_engine": asr_engine,
        "raw_transcript": raw_text,
        "processed_text": processed_text,
        "prompt_hi": turn_out.prompt_hi,
        "prompt_en": turn_out.prompt_en,
        "normalized_tts_text": norm_tts,
        "audio_base64": base64.b64encode(tts_res.audio_bytes).decode("ascii"),
        "step_index": turn_out.step_index,
        "total_steps": turn_out.total_steps,
        "current_slot": turn_out.session.current_slot,
        "slots": turn_out.session.slots,
        "citations": [c.model_dump() for c in turn_out.session.citations],
        "safe_refusal": turn_out.safe_refusal,
        "offer_helper_fallback": turn_out.offer_helper_fallback,
        "candidates": turn_out.candidates,
        "readback_confirmed": turn_out.session.readback_confirmed,
        "rbios_admissible": turn_out.session.rbios_admissible,
        "rbios_admissibility_reason": turn_out.session.rbios_admissibility_reason,
    }


@app.post("/api/v1/edit-field")
async def edit_field(req: EditFieldRequest):
    store = _store()
    session = store.get_session(req.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found or expired.")

    turn_out = _FSM.edit_field(session, req.field_name, req.new_value)
    store.save_session(turn_out.session)

    norm_tts = normalize_for_tts(turn_out.prompt_hi)
    tts_res = await _PROVIDERS.tts.synthesize(norm_tts, language=settings.TARGET_LANG, pace="slow")
    return {
        "session_id": session.session_id,
        "state": turn_out.session.state,
        "slots": turn_out.session.slots,
        "readback_confirmed": turn_out.session.readback_confirmed,
        "prompt_hi": turn_out.prompt_hi,
        "prompt_en": turn_out.prompt_en,
        "normalized_tts_text": norm_tts,
        "audio_base64": base64.b64encode(tts_res.audio_bytes).decode("ascii"),
        "offer_helper_fallback": turn_out.offer_helper_fallback,
        "candidates": turn_out.candidates,
    }


@app.post("/api/v1/confirm-readback")
async def confirm_readback(req: ConfirmReadbackRequest):
    store = _store()
    session = store.get_session(req.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found or expired.")
    if session.state not in {FSMState.READBACK_GATE, FSMState.GENERATE}:
        raise HTTPException(status_code=400, detail="Session is not ready for read-back confirmation.")

    if req.confirmed:
        session.readback_confirmed = True
        session.state = FSMState.GENERATE
        hi = "धन्यवाद! आपने सभी जानकारी की पुष्टि कर दी है। अब आप दस्तावेज़ डाउनलोड कर सकते हैं।"
        en = "Thank you! Read-back confirmed. You may now generate and download your document."
    else:
        session.readback_confirmed = False
        session.state = FSMState.READBACK_GATE
        hi, en = build_readback_summary(session)

    store.save_session(session)
    norm_tts = normalize_for_tts(hi)
    tts_res = await _PROVIDERS.tts.synthesize(norm_tts, language=settings.TARGET_LANG, pace="slow")
    return {
        "session_id": session.session_id,
        "state": session.state,
        "readback_confirmed": session.readback_confirmed,
        "prompt_hi": hi,
        "prompt_en": en,
        "audio_base64": base64.b64encode(tts_res.audio_bytes).decode("ascii"),
    }


@app.post("/api/v1/generate-document")
async def generate_document(req: GenerateDocRequest):
    store = _store()
    session = store.get_session(req.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found or expired.")

    # NON-NEGOTIABLE HARD GATE
    if not session.readback_confirmed or session.state != FSMState.GENERATE:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Spoken read-back must be confirmed (readback_confirmed=True and state=GENERATE) before document generation.",
        )

    out_dir = settings.ARTIFACTS_DIR / session.session_id
    out_dir.mkdir(parents=True, exist_ok=True)

    if session.workflow == WorkflowType.BANK_KYC_UPDATE:
        form = KYCUpdateForm(**session.slots)
        pdf_path = fill_kyc_pdf(form, out_dir / "kyc_update_filled.pdf")
        checklist_hi = (
            "आपका KYC अपडेट फॉर्म तैयार है। जमा करने के 3 आसान और मुफ्त कदम: "
            "1. फॉर्म का प्रिंट निकालकर नीचे हस्ताक्षर या अंगूठा लगाएं। "
            "2. आधार या वोटर कार्ड की एक फोटोकॉपी साथ रखें। "
            "3. अपनी बैंक शाखा में मुफ्त जमा करें या 70+ उम्र होने पर डोरस्टेप सेवा मांगें।"
        )
        checklist_en = (
            "Your KYC Update Form is ready. 3 free steps: "
            "1. Print and sign/thumb-impression at the bottom. "
            "2. Attach a copy of your Aadhaar/Voter ID. "
            "3. Submit free at your bank branch, or request doorstep service if 70+."
        )
        session.generated_files = [pdf_path.name]
        store.save_session(session)

        norm_tts = normalize_for_tts(checklist_hi)
        tts_res = await _PROVIDERS.tts.synthesize(norm_tts, language=settings.TARGET_LANG, pace="slow")
        return {
            "session_id": session.session_id,
            "workflow": session.workflow,
            "pdf_url": f"/api/v1/documents/{session.session_id}/{pdf_path.name}",
            "checklist_hi": checklist_hi,
            "checklist_en": checklist_en,
            "audio_base64": base64.b64encode(tts_res.audio_bytes).decode("ascii"),
        }

    # RBIOS_GRIEVANCE
    g_form = RBIOSGrievanceForm(**session.slots)
    pkg = generate_grievance_package(
        form=g_form,
        is_level2=bool(session.rbios_admissible),
        output_dir=out_dir,
    )
    session.generated_files = [pkg.pdf_path.name, "grievance_en.txt", "grievance_hi.txt"]
    store.save_session(session)

    norm_tts = normalize_for_tts(pkg.checklist_hi)
    tts_res = await _PROVIDERS.tts.synthesize(norm_tts, language=settings.TARGET_LANG, pace="slow")
    return {
        "session_id": session.session_id,
        "workflow": session.workflow,
        "level": pkg.level,
        "rbios_admissible": session.rbios_admissible,
        "pdf_url": f"/api/v1/documents/{session.session_id}/{pkg.pdf_path.name}",
        "english_letter": pkg.english_letter,
        "hindi_letter": pkg.hindi_letter,
        "checklist_hi": pkg.checklist_hi,
        "checklist_en": pkg.checklist_en,
        "audio_base64": base64.b64encode(tts_res.audio_bytes).decode("ascii"),
    }


@app.get("/api/v1/documents/{session_id}/{filename}")
async def download_document(session_id: str, filename: str):
    safe_name = Path(filename).name
    target = settings.ARTIFACTS_DIR / session_id / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="Document not found or session expired.")
    media = "application/pdf" if safe_name.endswith(".pdf") else "text/plain; charset=utf-8"
    return FileResponse(path=str(target), filename=safe_name, media_type=media)


@app.post("/api/v1/consent-log")
async def log_consent_correction(req: ConsentLogRequest):
    if not req.consent_given:
        return {"logged": False, "reason": "Consent not granted."}
    if req.slot_type in PII_SLOTS:
        return {"logged": False, "reason": "PII slots are never logged for dialect training."}

    settings.CONSENT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "ts": int(time.time()),
        "slot_type": req.slot_type,
        "raw_transcript": req.raw_transcript,
        "corrected_value": req.corrected_value,
    }
    with settings.CONSENT_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"logged": True}
