"""Adapters for self-hosted AI4Bharat models (Indian infrastructure residency)."""

import base64
from typing import Optional
import httpx

from app.config import settings
from app.providers.base import (
    ASRProvider,
    ASRResult,
    TranslationProvider,
    TranslationResult,
    TTSProvider,
    TTSResult,
)


class AI4BharatASR(ASRProvider):
    """Adapter for self-hosted IndicConformer (600M) ASR service."""

    def __init__(self, endpoint_url: Optional[str] = None, timeout: float = 30.0):
        self.endpoint_url = endpoint_url or settings.AI4BHARAT_ASR_URL
        self.timeout = timeout

    async def transcribe(
        self,
        audio_bytes: bytes,
        language: str = "hi",
        dictionary_context: Optional[list[str]] = None,
    ) -> ASRResult:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            files = {"audio": ("utterance.wav", audio_bytes, "audio/wav")}
            data = {"language": language}
            if dictionary_context:
                data["context"] = ",".join(dictionary_context)
            resp = await client.post(self.endpoint_url, files=files, data=data)
            resp.raise_for_status()
            payload = resp.json()
            return ASRResult(
                text=payload.get("text", ""),
                engine="ai4bharat",
                language=payload.get("language", language),
                confidence=float(payload.get("confidence", 0.9)),
                is_mock=False,
            )


class AI4BharatTranslator(TranslationProvider):
    """Adapter for self-hosted IndicTrans2 (200M/1B) translation service."""

    def __init__(self, endpoint_url: Optional[str] = None, timeout: float = 20.0):
        self.endpoint_url = endpoint_url or settings.AI4BHARAT_TRANSLATE_URL
        self.timeout = timeout

    async def translate(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        if source_lang == target_lang:
            return TranslationResult(text=text, source_lang=source_lang, target_lang=target_lang)
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                self.endpoint_url,
                json={"text": text, "source_lang": source_lang, "target_lang": target_lang},
            )
            resp.raise_for_status()
            payload = resp.json()
            return TranslationResult(
                text=payload.get("translated_text", text),
                source_lang=source_lang,
                target_lang=target_lang,
                engine="indictrans2",
            )


class AI4BharatTTS(TTSProvider):
    """Adapter for self-hosted Indic-Parler-TTS / Indic-Speak."""

    def __init__(self, endpoint_url: Optional[str] = None, timeout: float = 30.0):
        self.endpoint_url = endpoint_url or settings.AI4BHARAT_TTS_URL
        self.timeout = timeout

    async def synthesize(self, text: str, language: str = "hi", pace: str = "slow") -> TTSResult:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                self.endpoint_url,
                json={"text": text, "language": language, "pace": pace},
            )
            resp.raise_for_status()
            payload = resp.json()
            audio_b64 = payload.get("audio_base64", "")
            audio_bytes = base64.b64decode(audio_b64) if audio_b64 else resp.content
            return TTSResult(
                audio_bytes=audio_bytes,
                sample_rate=int(payload.get("sample_rate", 16000)),
                mime_type="audio/wav",
                normalized_text=text,
                engine="indic_parler_tts",
            )
