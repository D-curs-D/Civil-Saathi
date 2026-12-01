"""Dual-ASR Router enforcing strict PII air-gap on external APIs."""

from typing import Literal, Optional

from app.core.schemas import FSMState
from app.providers.base import ASRProvider, ASRResult


InputMode = Literal["standard", "long_narrative", "helper_dictation"]

PII_SLOTS = frozenset(
    {
        "full_name",
        "father_or_spouse_name",
        "date_of_birth",
        "account_number",
        "account_chunk",
        "ifsc_code",
        "mobile_number",
        "pincode",
        "id_number_last4",
    }
)


class DualASRRouter:
    """
    Routes speech exclusively to self-hosted AI4Bharat ASR for:
      - All SLOT_FILL and READBACK_GATE turns
      - Any turn collecting PII slots (names, account numbers, mobile, PIN, IFSC, ID numbers)
      - Standard dialectal Hindi/UP-MP speech

    Wispr Flow Voice Interface API may ONLY be invoked in:
      - DIAGNOSE when input_mode == "long_narrative"
      - HELPER_DICTATION mode (non-PII narrative dictation)
    """

    def __init__(self, ai4bharat_asr: ASRProvider, wispr_asr: ASRProvider):
        self.ai4bharat_asr = ai4bharat_asr
        self.wispr_asr = wispr_asr

    def select_engine(
        self,
        state: FSMState,
        input_mode: InputMode = "standard",
        current_slot: Optional[str] = None,
    ) -> str:
        # Non-negotiable PII air-gap: SLOT_FILL, READBACK_GATE, or any PII slot -> AI4Bharat ONLY
        if state in {FSMState.SLOT_FILL, FSMState.READBACK_GATE, FSMState.GENERATE}:
            return "ai4bharat"
        if current_slot and current_slot in PII_SLOTS:
            return "ai4bharat"

        if state == FSMState.DIAGNOSE and input_mode == "long_narrative":
            return "wispr_flow"
        if input_mode == "helper_dictation" and state in {FSMState.DIAGNOSE, FSMState.RIGHTS_EXPLAIN}:
            return "wispr_flow"

        return "ai4bharat"

    async def transcribe(
        self,
        audio_bytes: bytes,
        state: FSMState,
        input_mode: InputMode = "standard",
        current_slot: Optional[str] = None,
        language: str = "hi",
        dictionary_context: Optional[list[str]] = None,
    ) -> ASRResult:
        engine = self.select_engine(state=state, input_mode=input_mode, current_slot=current_slot)
        if engine == "wispr_flow":
            return await self.wispr_asr.transcribe(
                audio_bytes=audio_bytes,
                language=language,
                dictionary_context=dictionary_context,
            )
        return await self.ai4bharat_asr.transcribe(
            audio_bytes=audio_bytes,
            language=language,
            dictionary_context=dictionary_context,
        )
