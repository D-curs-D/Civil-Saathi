"""Application configuration with Indian data residency and ephemeral TTL defaults."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Vernacular Rights & Paperwork Copilot (V1)"
    TARGET_LANG: str = "hi"
    PROVIDER_MODE: str = "mock"  # "mock" | "live"
    SESSION_TTL_SECONDS: int = 86400  # Strict 24h TTL

    DATA_DIR: Path = ROOT_DIR / "data"
    EPHEMERAL_DIR: Path = Path("/tmp/vrc_ephemeral")
    ARTIFACTS_DIR: Path = ROOT_DIR / "copilot_artifacts"
    CONSENT_LOG_PATH: Path = Path("/tmp/vrc_ephemeral/consent_corrections.jsonl")

    REDIS_URL: str = "redis://localhost:6379/0"
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "rbi_rules_v1"
    RAG_MIN_SCORE: float = 0.72

    # Self-hosted AI4Bharat endpoints (Indian infrastructure)
    AI4BHARAT_ASR_URL: str = "http://localhost:8001/asr"
    AI4BHARAT_TRANSLATE_URL: str = "http://localhost:8002/translate"
    AI4BHARAT_TTS_URL: str = "http://localhost:8003/tts"

    # Wispr Flow API (ONLY for DIAGNOSE long_narrative or HELPER_DICTATION; NEVER PII)
    WISPR_FLOW_API_URL: str = "https://api.wisprflow.ai/api/v1/dash/api"
    WISPR_FLOW_API_KEY: str = ""
    WISPR_FLOW_JWT_SECRET: str = ""

    # Grounded LLM endpoint (for phonetic repair / plain phrasing; never controls FSM)
    LLM_API_URL: str = ""
    LLM_API_KEY: str = ""

    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
