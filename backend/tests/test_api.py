import re

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.storage.repository import InMemoryRepository
from app.stellar.horizon_client import HorizonError

T = "GAIPQXYCAOKKK6LADPYJ34SIIZX3B35IJUFBZJZ2QUWVM6JQOTFC6MLE"
A = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
B = "GAYTWNZ5NKCNDCCAWU3US4JLIMRDHHEBPZEVRCHCA6HAV7BSL2MFNHQR"
F = "GAIH3ULLFQ4DGSECF2AR555KZ4KNDGEKN4AFI4SU2M7B43MGK3QJZNSR"
BASE = "https://fake"


def op(i, ts, payer, amount="1.0000000"):
    return {"id": str(i), "type": "payment", "created_at": ts, "transaction_successful": True, "transaction_hash": f"tx{i}",
            "asset_type": "native", "from": payer, "to": T, "amount": amount,
            "_links": {"self": {"href": f"{BASE}/operations/{i}"}}}


RECORDS = [op(3, "2026-12-03T12:00:00Z", B, "2.0000000"), op(2, "2026-12-02T12:00:00Z", A), op(1, "2026-12-02T01:00:00Z", A)]


def make_fetch(records=RECORDS, fail_payments=None, fail_after_first=False):
    state = {"pages": 0}

    def fetch(url):
        if "/payments" in url:
            if fail_payments:
                raise HorizonError(fail_payments)
            state["pages"] += 1
            if state["pages"] > 1:
                if fail_after_first:
                    raise HorizonError("timeout")
                return {"_embedded": {"records": []}, "_links": {"next": {"href": url}}}
            return {"_embedded": {"records": records}, "_links": {"next": {"href": url + "&p=2"}}}
        m = re.search(r"/accounts/(\w+)/operations", url)
        if m:
            acc = m.group(1)
            return {"_embedded": {"records": [{"type": "create_account", "account": acc, "funder": F,
                                               "_links": {"self": {"href": f"{BASE}/operations/first-{acc[:4]}"}}}]}}
        if "/transactions/" in url:
            return {"fee_account": A, "fee_charged": "100"}
        raise AssertionError(url)
    return fetch


def client(fetch):
    app = create_app(repo=InMemoryRepository(), fetch_factory=lambda network: (fetch, BASE))
    return TestClient(app), app


BODY = {"network": "testnet", "target": T, "start": "2026-12-02T00:00:00Z", "end": "2026-12-04T00:00:00Z",
        "asset": {"type": "native"},
        "scenario": {"lock_days": "7"},
        "costs": {"base_fee_stroops_per_operation": 100, "annual_opportunity_rate": "0.05"}}


def test_success_flow_complete_with_status_history():
    c, _ = client(make_fetch())
    r = c.post("/analyses", json=BODY)
    assert r.status_code == 202 and r.json()["status"] == "queued"
    rec = c.get(f"/analyses/{r.json()['id']}").json()
    assert rec["status"] == "complete" and rec["error"] is None
    assert [e["status"] for e in rec["status_history"]] == ["queued", "collecting", "analyzing", "complete"]
    act = rec["result"]["observations"]["activity"]
    assert (act["payment_count"], act["distinct_payers"], act["volume_stroops"]) == (3, 2, 40_000_000)
    assert rec["result"]["scenario"]["status"] == "complete" and rec["result"]["scenario"]["estimated_total_stroops"] > 0
    assert rec["result"]["data_quality"]["coverage"] == "complete" and rec["result"]["incomplete_reasons"] == []


def test_partial_data_is_partial_not_complete():
    c, _ = client(make_fetch(fail_after_first=True))   # period start never reached, source error on page 2
    rec = c.get(f"/analyses/{c.post('/analyses', json=BODY).json()['id']}").json()
    assert rec["status"] == "partial" and "source error" in rec["error"]
    assert rec["result"]["data_quality"]["coverage"] == "partial"
    assert rec["result"]["scenario"]["status"] == "partial_data"


def test_missing_scenario_inputs_is_partial():
    c, _ = client(make_fetch())
    body = {**BODY, "scenario": {}}
    rec = c.get(f"/analyses/{c.post('/analyses', json=body).json()['id']}").json()
    assert rec["status"] == "partial" and "lock_days" in rec["error"]
    assert rec["result"]["scenario"]["estimated_total_stroops"] is None


def test_source_failure_is_failed_with_reason():
    c, _ = client(make_fetch(fail_payments="HTTP 503"))
    rec = c.get(f"/analyses/{c.post('/analyses', json=BODY).json()['id']}").json()
    assert rec["status"] == "failed" and "HTTP 503" in rec["error"]
    assert rec["status_history"][-1]["status"] == "failed" and "scenario" not in rec["result"]


def test_unexpected_exception_is_failed_not_success():
    def boom(url):
        raise RuntimeError("bad")
    c, _ = client(boom)
    rec = c.get(f"/analyses/{c.post('/analyses', json=BODY).json()['id']}").json()
    assert rec["status"] == "failed" and "RuntimeError" in rec["error"]


def test_validation_errors_and_unknown_id():
    c, _ = client(make_fetch())
    assert c.post("/analyses", json={**BODY, "target": "bad"}).status_code == 422
    assert c.post("/analyses", json={**BODY, "start": "2026-12-05T00:00:00Z"}).status_code == 422
    assert c.post("/analyses", json={**BODY, "start": "2026-12-02T00:00:00"}).status_code == 422   # naive datetime
    assert c.post("/analyses", json={**BODY, "asset": {"type": "credit_alphanum4", "code": "USDC"}}).status_code == 422
    assert c.get("/analyses/does-not-exist").status_code == 404


def test_idempotency_key_does_not_duplicate():
    fetch = make_fetch()
    c, app = client(fetch)
    h = {"Idempotency-Key": "k1"}
    a = c.post("/analyses", json=BODY, headers=h)
    b = c.post("/analyses", json=BODY, headers=h)
    assert a.status_code == 202 and b.status_code == 200 and a.json()["id"] == b.json()["id"]
    assert len(app.state.repo._rows) == 1
    assert c.post("/analyses", json=BODY).json()["id"] != a.json()["id"]    # no key -> new analysis


def test_sensitivity_recalculates_without_mutating_original():
    c, _ = client(make_fetch())
    aid = c.post("/analyses", json=BODY).json()["id"]
    before = c.get(f"/analyses/{aid}").json()
    r = c.post(f"/analyses/{aid}/sensitivity", json={"changes": {"base_fee_stroops_per_operation": 200}})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["delta_stroops"] > 0
    assert [x["name"] for x in out["changed"]] == ["base_fee_stroops_per_operation"]
    assert c.get(f"/analyses/{aid}").json() == before


def test_sensitivity_errors():
    c, _ = client(make_fetch())
    assert c.post("/analyses/nope/sensitivity", json={"changes": {}}).status_code == 404
    aid = c.post("/analyses", json=BODY).json()["id"]
    assert c.post(f"/analyses/{aid}/sensitivity", json={"changes": {"bogus": 1}}).status_code == 422
    assert c.post(f"/analyses/{aid}/sensitivity", json={"changes": {"lock_days": "-1"}}).status_code == 422
    failed, _ = client(make_fetch(fail_payments="boom"))
    fid = failed.post("/analyses", json=BODY).json()["id"]
    assert failed.post(f"/analyses/{fid}/sensitivity", json={"changes": {}}).status_code == 409
