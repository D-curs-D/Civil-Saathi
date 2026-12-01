"""Provider interfaces for ASR, Translation, TTS, and grounded LLM repair."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ASRResult:
    text: str
    engine: str  # "ai4bharat" | "wispr_flow"
    language: str = "hi"
    confidence: float = 0.95
    is_mock: bool = False


@dataclass
class TranslationResult:
    text: str
    source_lang: str
    target_lang: str
    engine: str = "indictrans2"


@dataclass
class TTSResult:
    audio_bytes: bytes
    sample_rate: int = 16000
    mime_type: str = "audio/wav"
    normalized_text: str = ""
    engine: str = "indic_parler_tts"


@dataclass
class RepairResult:
    repaired_value: str
    was_repaired: bool
    confidence: float = 0.9
    notes: str = ""


class ASRProvider(ABC):
    @abstractmethod
    async def transcribe(
        self,
        audio_bytes: bytes,
        language: str = "hi",
        dictionary_context: Optional[list[str]] = None,
    ) -> ASRResult:
        """Transcribe 16kHz mono PCM WAV audio."""


class TranslationProvider(ABC):
    @abstractmethod
    async def translate(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        """Translate between Indian languages and English."""


class TTSProvider(ABC):
    @abstractmethod
    async def synthesize(self, text: str, language: str = "hi", pace: str = "slow") -> TTSResult:
        """Synthesize calm, slow-paced speech."""


class LLMProvider(ABC):
    @abstractmethod
    async def phonetic_repair(
        self,
        raw_transcript: str,
        question_prompt: str,
        slot_type: str,
        glossary: list[str] | None = None,
    ) -> RepairResult:
        """Repair misheard ASR output using question context and civic/banking glossary."""
