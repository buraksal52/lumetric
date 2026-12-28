from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.api import AnalysisStatus
from app.storage.sqlite_repository import SqliteRepository
from tests.test_api import BASE, BODY, RECORDS, T, make_fetch, op


def app_for(path, fetch=None):
    # make_fetch is stateful (page counter), so each analysis gets its own fetch unless one is supplied
    return create_app(repo=SqliteRepository(str(path)), fetch_factory=lambda n: (fetch or make_fetch(), BASE))


def test_save_read_and_restart_preserve_everything(tmp_path):
    db = tmp_path / "h.db"
    c = TestClient(app_for(db))
    aid = c.post("/analyses", json=BODY, headers={"Idempotency-Key": "k"}).json()["id"]
    before = c.get(f"/analyses/{aid}").json()
    assert before["status"] == "complete"
    c.app.state.repo.close()

    c2 = TestClient(app_for(db))                       # "restart": new process objects, same file
    after = c2.get(f"/analyses/{aid}").json()
    assert after == before
    assert [e["status"] for e in after["status_history"]] == ["queued", "collecting", "analyzing", "complete"]
    assert after["request"]["scenario"]["lock_days"] == "7"        # Decimal kept as exact string
    again = c2.post("/analyses", json=BODY, headers={"Idempotency-Key": "k"})   # idempotency survives restart
    assert again.status_code == 200 and again.json()["id"] == aid
    assert len(c2.get("/analyses").json()) == 1


def test_separate_analyses_listed_newest_first_and_filtered(tmp_path):
    c = TestClient(app_for(tmp_path / "h.db"))
    a = c.post("/analyses", json=BODY).json()["id"]
    b = c.post("/analyses", json={**BODY, "end": "2026-12-03T12:00:00Z"}).json()["id"]
    other = c.post("/analyses", json={**BODY, "target": "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"}).json()["id"]
    lst = c.get("/analyses").json()
    assert [x["id"] for x in lst] == [other, b, a]
    only = c.get("/analyses", params={"target": T}).json()
    assert [x["id"] for x in only] == [b, a]
    sa, sb = c.get(f"/analyses/{a}").json(), c.get(f"/analyses/{b}").json()
    assert sa["result"]["observations"]["activity"]["payment_count"] == 3
    assert sb["result"]["observations"]["activity"]["payment_count"] == 2          # different period, own result
    s = only[1]
    assert s["scenario"] == "controlled_target" and s["scenario_version"] == "0.2.0" and s["status"] == "complete"
    assert s["estimated_total_stroops"] == sa["result"]["scenario"]["estimated_total_stroops"]
    assert len(c.get("/analyses", params={"limit": 1, "offset": 1}).json()) == 1


def test_monetary_precision_is_exact_beyond_int64(tmp_path):
    big = "922337203685.4775807"                                  # int64 max stroops
    records = [op(2, "2026-12-03T00:00:00Z", "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5", big),
               op(1, "2026-12-02T12:00:00Z", "GAYTWNZ5NKCNDCCAWU3US4JLIMRDHHEBPZEVRCHCA6HAV7BSL2MFNHQR", "0.0000001")]
    c = TestClient(app_for(tmp_path / "p.db", make_fetch(records)))
    aid = c.post("/analyses", json=BODY).json()["id"]
    c.app.state.repo.close()
    rec = TestClient(app_for(tmp_path / "p.db")).get(f"/analyses/{aid}").json()
    assert rec["result"]["observations"]["activity"]["volume_stroops"] == 9223372036854775807 + 1
    assert rec["request"]["costs"]["annual_opportunity_rate"] == "0.05"
    assert Decimal(rec["result"]["scenario"]["plan"]["parameters"]["lock_days"]) == Decimal(7)


def test_failed_and_partial_statuses_persist(tmp_path):
    db = tmp_path / "f.db"
    c = TestClient(app_for(db, make_fetch(fail_payments="HTTP 503")))
    aid = c.post("/analyses", json=BODY).json()["id"]
    c.app.state.repo.close()
    rec = TestClient(app_for(db)).get(f"/analyses/{aid}").json()
    assert rec["status"] == AnalysisStatus.FAILED.value and "HTTP 503" in rec["error"]
