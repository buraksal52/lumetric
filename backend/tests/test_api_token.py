"""HARD-02: optional shared bearer token."""
from fastapi.testclient import TestClient

from app.main import create_app
from app.storage.repository import InMemoryRepository

BODY = {"network": "testnet", "target": "GB6AX3RU5CEF5S4PTDY2HKN3QUVTMT5PEA6AKGEUGGDZ3XADIJ2RCQKL", "start": "2026-01-01T00:00:00Z", "end": "2026-01-02T00:00:00Z",
        "asset": {"type": "native"}}


def _client(monkeypatch, token):
    if token is None:
        monkeypatch.delenv("API_TOKEN", raising=False)
    else:
        monkeypatch.setenv("API_TOKEN", token)
    repo = InMemoryRepository()
    return TestClient(create_app(repo=repo, fetch_factory=lambda n: (lambda url: {"_embedded": {"records": []}, "_links": {}}, "x"))), repo


def test_unset_token_changes_nothing(monkeypatch):
    c, _ = _client(monkeypatch, None)
    assert c.get("/analyses").status_code == 200


def test_token_required_and_nothing_created_without_it(monkeypatch):
    c, repo = _client(monkeypatch, "s3cret-token")
    assert c.get("/health").status_code == 200
    for r in (c.get("/analyses"), c.post("/analyses", json=BODY), c.get("/analyses/x/evidence"),
              c.get("/analyses", headers={"Authorization": "Bearer wrong"}), c.get("/analyses", headers={"Authorization": "s3cret-token"})):
        assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"
        assert "s3cret-token" not in r.text
    assert repo.list() == []


def test_right_token_works(monkeypatch):
    c, repo = _client(monkeypatch, "s3cret-token")
    h = {"Authorization": "Bearer s3cret-token"}
    assert c.get("/analyses", headers=h).status_code == 200
    assert c.post("/analyses", json=BODY, headers=h).status_code == 202 and len(repo.list()) == 1


def test_campaign_endpoint_keeps_its_own_token(monkeypatch):
    c, _ = _client(monkeypatch, "s3cret-token")
    r = c.post("/campaigns/1/attest", json={"analysis_id": "a", "policy_hash": "0" * 64, "expires_at": 1})
    assert r.status_code == 503  # reaches the campaign router (not configured), not blocked by API_TOKEN
