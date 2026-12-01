"""Deterministic CPU-only mock providers for offline development and CI testing."""

import io
import re
import struct
import wave
from typing import Optional

from app.providers.base import (
    ASRProvider,
    ASRResult,
    LLMProvider,
    RepairResult,
    TranslationProvider,
    TranslationResult,
    TTSProvider,
    TTSResult,
)


def _make_minimal_wav(duration_sec: float = 0.1, sample_rate: int = 16000) -> bytes:
    """Create a valid 16kHz mono PCM WAV buffer with silence."""
    buf = io.BytesIO()
    num_samples = int(duration_sec * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<" + "h" * num_samples, *([0] * num_samples)))
    return buf.getvalue()


def _decode_mock_audio(audio_bytes: bytes, default_text: str) -> str:
    """Allow tests to pass `TEXT:<utterance>` inside audio_bytes for deterministic simulation."""
    if audio_bytes.startswith(b"TEXT:"):
        return audio_bytes[5:].decode("utf-8", errors="replace").strip()
    return default_text


class MockAI4BharatASR(ASRProvider):
    """Simulates self-hosted IndicConformer (600M) for dialectal Hindi & verbatim PII."""

    async def transcribe(
        self,
        audio_bytes: bytes,
        language: str = "hi",
        dictionary_context: Optional[list[str]] = None,
    ) -> ASRResult:
        text = _decode_mock_audio(
            audio_bytes,
            "मेरा बैंक खाता बंद हो गया है, KYC अपडेट करना है।",
        )
        return ASRResult(
            text=text,
            engine="ai4bharat",
            language=language,
            confidence=0.94,
            is_mock=True,
        )


class MockWisprFlowASR(ASRProvider):
    """Simulates Wispr Flow Voice Interface API (filler removal & self-correction cleanup)."""

    FILLER_PATTERN = re.compile(
        r"\b(um+|uh+|er+|matlab|wo kya kehte hain|basically|actually|hmmm+)\b",
        re.IGNORECASE,
    )

    async def transcribe(
        self,
        audio_bytes: bytes,
        language: str = "hi",
        dictionary_context: Optional[list[str]] = None,
    ) -> ASRResult:
        raw = _decode_mock_audio(
            audio_bytes,
            "Um matlab mera SBI nahi PNB account freeze ho gaya hai last month se aur branch wale sunte nahi.",
        )
        cleaned = self.FILLER_PATTERN.sub("", raw)
        # Simple self-correction simulation: "X nahi Y" -> "Y"
        cleaned = re.sub(r"\b(\w+)\s+nahi\s+(\w+)\b", r"\2", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,.")
        return ASRResult(
            text=cleaned,
            engine="wispr_flow",
            language=language,
            confidence=0.96,
            is_mock=True,
        )


class MockIndicTrans2(TranslationProvider):
    """Deterministic translation mock between Hindi/dialects and English."""

    HI_TO_EN_PHRASES = {
        "केवाईसी": "KYC",
        "खाता": "account",
        "बंद": "frozen",
        "पेंशन": "pension",
        "शिकायत": "complaint",
        "लोकपाल": "ombudsman",
        "बैंक": "bank",
        "पैसे": "money",
        "रुपये": "rupees",
    }

    async def translate(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        if source_lang == target_lang:
            return TranslationResult(text=text, source_lang=source_lang, target_lang=target_lang)
        translated = text
        if source_lang.startswith("hi") and target_lang.startswith("en"):
            for hi, en in self.HI_TO_EN_PHRASES.items():
                translated = translated.replace(hi, en)
        return TranslationResult(text=translated, source_lang=source_lang, target_lang=target_lang)


class MockIndicParlerTTS(TTSProvider):
    """Deterministic mock for self-hosted Indic-Parler-TTS."""

    async def synthesize(self, text: str, language: str = "hi", pace: str = "slow") -> TTSResult:
        return TTSResult(
            audio_bytes=_make_minimal_wav(0.15),
            sample_rate=16000,
            mime_type="audio/wav",
            normalized_text=text,
            engine="indic_parler_tts_mock",
        )


class MockLLMProvider(LLMProvider):
    """Deterministic phonetic repair for Indian civic/banking speech."""

    HINDI_DIGIT_MAP = {
        "शून्य": "0", "जीरो": "0", "zero": "0",
        "एक": "1", "one": "1",
        "दो": "2", "two": "2",
        "तीन": "3", "three": "3",
        "चार": "4", "four": "4",
        "पांच": "5", "पाँच": "5", "five": "5",
        "छह": "6", "छः": "6", "six": "6",
        "सात": "7", "seven": "7",
        "आठ": "8", "eight": "8",
        "नौ": "9", "nine": "9",
    }

    PHONETIC_FIXES = {
        "एसबीआईएन": "SBIN",
        "एस बी आई एन": "SBIN",
        "पीयूएनबी": "PUNB",
        "बीएआरबी": "BARB",
        "यूबीआईएन": "UBIN",
        "सीएनआरबी": "CNRB",
        "आईएफएससी": "IFSC",
        "केवाईसी": "KYC",
    }

    async def phonetic_repair(
        self,
        raw_transcript: str,
        question_prompt: str,
        slot_type: str,
        glossary: list[str] | None = None,
    ) -> RepairResult:
        repaired = raw_transcript.strip()
        original = repaired

        if slot_type in {"pincode", "mobile_number", "account_chunk", "account_number", "digits"}:
            tokens = re.split(r"[\s,\-]+", repaired)
            mapped_tokens = [self.HINDI_DIGIT_MAP.get(t.lower(), t) for t in tokens]
            joined = "".join(mapped_tokens)
            digits_only = re.sub(r"\D", "", joined)
            if digits_only:
                repaired = digits_only
        elif slot_type == "ifsc_code":
            for src, dst in self.PHONETIC_FIXES.items():
                repaired = repaired.replace(src, dst)
            repaired = re.sub(r"\s+", "", repaired).upper()

        return RepairResult(
            repaired_value=repaired,
            was_repaired=(repaired != original),
            confidence=0.92,
            notes="mock_phonetic_repair",
        )
