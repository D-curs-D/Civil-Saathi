"""Ephemeral session store backed by Redis with in-memory fallback and strict 24h TTL."""

import shutil
import time
from typing import Optional
import uuid

from app.config import settings
from app.core.schemas import SessionState


class EphemeralSessionStore:
    """Enforces 24h (86400s) TTL auto-purge and immediate session wipe."""

    def __init__(self, redis_url: Optional[str] = None, ttl_seconds: Optional[int] = None):
        self.ttl_seconds = ttl_seconds or settings.SESSION_TTL_SECONDS
        self._memory: dict[str, tuple[str, float]] = {}
        self._redis = None
        url = redis_url or settings.REDIS_URL
        if url:
            try:
                import redis  # type: ignore

                client = redis.Redis.from_url(url, decode_responses=True, socket_connect_timeout=1)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None

    def _key(self, session_id: str) -> str:
        return f"vrc:session:{session_id}"

    def create_session(self, session_id: Optional[str] = None) -> SessionState:
        sid = session_id or str(uuid.uuid4())
        state = SessionState(session_id=sid)
        self.save_session(state)
        return state

    def save_session(self, state: SessionState) -> None:
        state.updated_at = time.time()
        payload = state.model_dump_json()
        if self._redis is not None:
            self._redis.setex(self._key(state.session_id), self.ttl_seconds, payload)
        else:
            expires_at = time.time() + self.ttl_seconds
            self._memory[state.session_id] = (payload, expires_at)

    def get_session(self, session_id: str) -> Optional[SessionState]:
        if self._redis is not None:
            raw = self._redis.get(self._key(session_id))
            if raw is None:
                return None
            return SessionState.model_validate_json(raw)

        entry = self._memory.get(session_id)
        if entry is None:
            return None
        payload, expires_at = entry
        if time.time() > expires_at:
            self._memory.pop(session_id, None)
            return None
        return SessionState.model_validate_json(payload)

    def get_ttl(self, session_id: str) -> int:
        if self._redis is not None:
            return int(self._redis.ttl(self._key(session_id)))
        entry = self._memory.get(session_id)
        if entry is None:
            return -2
        return max(0, int(entry[1] - time.time()))

    def delete_session(self, session_id: str) -> bool:
        """Immediately wipe session state, PII, and any ephemeral audio/PDFs."""
        deleted = False
        if self._redis is not None:
            deleted = bool(self._redis.delete(self._key(session_id)))
        if session_id in self._memory:
            self._memory.pop(session_id, None)
            deleted = True

        for base_dir in (settings.EPHEMERAL_DIR, settings.ARTIFACTS_DIR):
            session_dir = base_dir / session_id
            if session_dir.exists():
                shutil.rmtree(session_dir, ignore_errors=True)
                deleted = True
        return deleted


_STORE = EphemeralSessionStore()


def get_session_store() -> EphemeralSessionStore:
    return _STORE
