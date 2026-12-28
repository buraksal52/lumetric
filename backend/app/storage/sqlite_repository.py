"""SQLite analysis history (API-02). Single-process demo storage: one connection guarded by a lock.

Requests and results are stored as JSON text. Money is integer stroops (Python ints, never floats) and
Decimal parameters are stored as strings, so values read back exactly. No monetary column is used for arithmetic.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime
from typing import Any

from app.schemas.api import AnalysisRecord, AnalysisStatus, StatusEvent
from app.storage.repository import now

SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id TEXT PRIMARY KEY,
    idempotency_key TEXT UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    status TEXT NOT NULL,
    error TEXT,
    network TEXT NOT NULL,
    target TEXT NOT NULL,
    request_json TEXT NOT NULL,
    result_json TEXT,
    history_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analyses_target ON analyses(target, created_at);
"""


def path_from_url(url: str) -> str:
    if not url.startswith("sqlite:///"):
        raise ValueError("only sqlite:/// URLs are supported")
    return url[len("sqlite:///"):]


class SqliteRepository:
    def __init__(self, path: str) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None

    def _db(self) -> sqlite3.Connection:
        if self._conn is None:
            c = sqlite3.connect(self._path, check_same_thread=False)
            c.row_factory = sqlite3.Row
            c.executescript(SCHEMA)
            self._conn = c
        return self._conn

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    @staticmethod
    def _row(r: sqlite3.Row) -> AnalysisRecord:
        return AnalysisRecord(
            id=r["id"], idempotency_key=r["idempotency_key"], created_at=datetime.fromisoformat(r["created_at"]),
            updated_at=datetime.fromisoformat(r["updated_at"]), status=AnalysisStatus(r["status"]), error=r["error"],
            request=json.loads(r["request_json"]), result=json.loads(r["result_json"]) if r["result_json"] else None,
            status_history=[StatusEvent.model_validate(e) for e in json.loads(r["history_json"])])

    def create(self, request: dict[str, Any], idempotency_key: str | None):
        with self._lock:
            db = self._db()
            if idempotency_key:
                row = db.execute("SELECT * FROM analyses WHERE idempotency_key = ?", (idempotency_key,)).fetchone()
                if row:
                    return self._row(row), False
            t = now()
            rec = AnalysisRecord(id=str(uuid.uuid4()), idempotency_key=idempotency_key, created_at=t, updated_at=t,
                                 status=AnalysisStatus.QUEUED, request=request,
                                 status_history=[StatusEvent(status=AnalysisStatus.QUEUED, at=t)])
            with db:
                db.execute(
                    "INSERT INTO analyses (id, idempotency_key, created_at, updated_at, status, error, network, target,"
                    " request_json, result_json, history_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (rec.id, idempotency_key, t.isoformat(), t.isoformat(), rec.status.value, None, request["network"],
                     request["target"], json.dumps(request), None,
                     json.dumps([e.model_dump(mode="json") for e in rec.status_history])))
            return rec, True

    def get(self, analysis_id: str):
        with self._lock:
            row = self._db().execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            return self._row(row) if row else None

    def set_status(self, analysis_id: str, status: AnalysisStatus, error: str | None = None) -> None:
        with self._lock:
            db = self._db()
            row = db.execute("SELECT history_json FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            if row is None:
                raise KeyError(analysis_id)
            t = now()
            hist = json.loads(row["history_json"]) + [StatusEvent(status=status, at=t).model_dump(mode="json")]
            with db:
                db.execute("UPDATE analyses SET status=?, error=?, updated_at=?, history_json=? WHERE id=?",
                           (status.value, error, t.isoformat(), json.dumps(hist), analysis_id))

    def set_result(self, analysis_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            db = self._db()
            with db:
                cur = db.execute("UPDATE analyses SET result_json=?, updated_at=? WHERE id=?",
                                 (json.dumps(result), now().isoformat(), analysis_id))
            if cur.rowcount == 0:
                raise KeyError(analysis_id)

    def list(self, target: str | None = None, limit: int = 50, offset: int = 0):
        with self._lock:
            q, args = "SELECT * FROM analyses", []
            if target:
                q, args = q + " WHERE target = ?", [target]
            q += " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?"
            return [self._row(r) for r in self._db().execute(q, (*args, limit, offset)).fetchall()]

    def fail_interrupted(self, reason: str) -> list[str]:
        """Mark every non-terminal analysis failed; returns their ids. Call only at startup of the single process that owns the store."""
        with self._lock:
            ids = [r["id"] for r in self._db().execute(
                "SELECT id FROM analyses WHERE status IN (?,?,?)",
                (AnalysisStatus.QUEUED.value, AnalysisStatus.COLLECTING.value, AnalysisStatus.ANALYZING.value)).fetchall()]
        for i in ids:
            self.set_status(i, AnalysisStatus.FAILED, reason)
        return ids
