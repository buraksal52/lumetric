"""HARD-01: analyses interrupted by a restart become failed with a clear reason; finished ones are untouched."""
from fastapi.testclient import TestClient

from app.main import INTERRUPTED, create_app
from app.schemas.api import AnalysisStatus
from app.storage.repository import InMemoryRepository
from app.storage.sqlite_repository import SqliteRepository

REQ = {"network": "testnet", "target": "G" + "A" * 55, "start": "2026-01-01T00:00:00Z", "end": "2026-01-02T00:00:00Z"}


def _seed(repo):
    ids = {}
    for name, status in [("queued", AnalysisStatus.QUEUED), ("collecting", AnalysisStatus.COLLECTING),
                         ("analyzing", AnalysisStatus.ANALYZING), ("complete", AnalysisStatus.COMPLETE),
                         ("partial", AnalysisStatus.PARTIAL), ("failed", AnalysisStatus.FAILED)]:
        rec, _ = repo.create({**REQ, "n": name}, None)
        if status != AnalysisStatus.QUEUED:
            repo.set_status(rec.id, status, "old error" if status == AnalysisStatus.FAILED else None)
        ids[name] = rec.id
    return ids


def _check(repo, ids):
    for n in ("queued", "collecting", "analyzing"):
        r = repo.get(ids[n])
        assert r.status == AnalysisStatus.FAILED and r.error == INTERRUPTED
        assert r.status_history[-1].status == AnalysisStatus.FAILED
    assert repo.get(ids["complete"]).status == AnalysisStatus.COMPLETE
    assert repo.get(ids["partial"]).status == AnalysisStatus.PARTIAL
    f = repo.get(ids["failed"]); assert f.status == AnalysisStatus.FAILED and f.error == "old error"


def test_in_memory_fail_interrupted():
    repo = InMemoryRepository(); ids = _seed(repo)
    assert sorted(repo.fail_interrupted(INTERRUPTED)) == sorted([ids["queued"], ids["collecting"], ids["analyzing"]])
    _check(repo, ids)
    assert repo.fail_interrupted(INTERRUPTED) == []


def test_real_restart_with_sqlite_file(tmp_path):
    path = str(tmp_path / "r.db")
    first = SqliteRepository(path); ids = _seed(first); first.close()      # "server stops"
    second = SqliteRepository(path)
    app = create_app(repo=second)                                           # "server starts again"
    _check(second, ids)
    body = TestClient(app).get(f"/analyses/{ids['collecting']}").json()
    assert body["status"] == "failed" and "interrupted" in body["error"]
    second.close()
