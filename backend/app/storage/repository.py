"""Analysis record storage. API-01 uses the in-memory implementation; API-02 adds SQLite behind the same interface."""
from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Protocol

from app.schemas.api import TERMINAL, AnalysisRecord, AnalysisStatus, StatusEvent


def now() -> datetime:
    return datetime.now(timezone.utc)


class Repository(Protocol):
    def create(self, request: dict[str, Any], idempotency_key: str | None) -> tuple[AnalysisRecord, bool]: ...
    def get(self, analysis_id: str) -> AnalysisRecord | None: ...
    def set_status(self, analysis_id: str, status: AnalysisStatus, error: str | None = None) -> None: ...
    def set_result(self, analysis_id: str, result: dict[str, Any]) -> None: ...
    def list(self, target: str | None = None, limit: int = 50, offset: int = 0) -> list[AnalysisRecord]: ...
    def fail_interrupted(self, reason: str) -> list[str]: ...


class InMemoryRepository:
    def __init__(self) -> None:
        self._rows: dict[str, AnalysisRecord] = {}
        self._keys: dict[str, str] = {}
        self._lock = threading.Lock()

    def create(self, request, idempotency_key):
        """Returns (record, created). The same idempotency key returns the existing record, not a new one."""
        with self._lock:
            if idempotency_key and idempotency_key in self._keys:
                return self._rows[self._keys[idempotency_key]].model_copy(deep=True), False
            t = now()
            rec = AnalysisRecord(id=str(uuid.uuid4()), idempotency_key=idempotency_key, created_at=t, updated_at=t,
                                 status=AnalysisStatus.QUEUED, request=request,
                                 status_history=[StatusEvent(status=AnalysisStatus.QUEUED, at=t)])
            self._rows[rec.id] = rec
            if idempotency_key:
                self._keys[idempotency_key] = rec.id
            return rec.model_copy(deep=True), True

    def get(self, analysis_id):
        with self._lock:
            r = self._rows.get(analysis_id)
            return r.model_copy(deep=True) if r else None

    def set_status(self, analysis_id, status, error=None):
        with self._lock:
            r = self._rows[analysis_id]
            t = now()
            r.status, r.error, r.updated_at = status, error, t
            r.status_history.append(StatusEvent(status=status, at=t))

    def set_result(self, analysis_id, result):
        with self._lock:
            r = self._rows[analysis_id]
            r.result, r.updated_at = result, now()

    def list(self, target=None, limit=50, offset=0):
        with self._lock:
            rows = [r for r in self._rows.values() if target is None or r.request["target"] == target]
            rows.sort(key=lambda r: (r.created_at, r.id), reverse=True)
            return [r.model_copy(deep=True) for r in rows[offset:offset + limit]]

    def fail_interrupted(self, reason):
        """Mark every non-terminal analysis failed; returns their ids. Call only at startup of the single process that owns the store."""
        with self._lock:
            ids = [r.id for r in self._rows.values() if r.status not in TERMINAL]
        for i in ids:
            self.set_status(i, AnalysisStatus.FAILED, reason)
        return ids
