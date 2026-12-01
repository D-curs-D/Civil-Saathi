"""Adapter for Wispr Flow Voice Interface API (restricted to non-PII narrative/helper dictation)."""

import base64
import time
from typing import Optional
import httpx
import jwt

from app.config import settings
from app.providers.base import ASRProvider, ASRResult


class WisprFlowASR(ASRProvider):
    """
    Wispr Flow Voice Interface API adapter.
    SECURITY INVARIANT: Only invoked by DualASRRouter when state == DIAGNOSE
    with input_mode == 'long_narrative', or helper_dictation mode without PII.
    """

    def __init__(
        self,
        api_url: Optional[str] = None,
        api_key: Optional[str] = None,
        jwt_secret: Optional[str] = None,
        timeout: float = 30.0,
    ):
        self.api_url = api_url or settings.WISPR_FLOW_API_URL
        self.api_key = api_key or settings.WISPR_FLOW_API_KEY
        self.jwt_secret = jwt_secret or settings.WISPR_FLOW_JWT_SECRET
        self.timeout = timeout

    def _mint_backend_jwt(self) -> str:
        """Mint a short-lived backend JWT when JWT secret is configured."""
        if not self.jwt_secret:
            if not self.api_key:
                raise RuntimeError(
                    "Wispr Flow API key not set. Set WISPR_FLOW_API_KEY or use PROVIDER_MODE=mock."
                )
            return self.api_key
        now = int(time.time())
        payload = {"iat": now, "exp": now + 300, "scope": "voice_dictation"}
        return jwt.encode(payload, self.jwt_secret, algorithm="HS256")

    async def transcribe(
        self,
        audio_bytes: bytes,
        language: str = "hi",
        dictionary_context: Optional[list[str]] = None,
    ) -> ASRResult:
        token = self._mint_backend_jwt()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        payload = {
            "audio": base64.b64encode(audio_bytes).decode("ascii"),
            "audio_encoding": "pcm_wav_16khz",
            "languages": ["hi", "en"],
            "dictionary_context": dictionary_context
            or ["KYC", "IFSC", "RB-IOS", "Ombudsman", "passbook", "pension", "Aadhaar"],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(self.api_url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return ASRResult(
                text=data.get("text", ""),
                engine="wispr_flow",
                language=language,
                confidence=float(data.get("confidence", 0.95)),
                is_mock=False,
            )
