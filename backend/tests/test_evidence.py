import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from app.core.evidence import EvidenceError, build_evidence, canonical_bytes, compute_hash, verify_evidence
from app.main import create_app
from app.schemas.api import AnalysisRecord, AnalysisStatus
from app.storage.repository import InMemoryRepository
from tests.test_api import BASE, BODY, make_fetch


def run(body=BODY, fetch=None):
    app = create_app(repo=InMemoryRepository(), fetch_factory=lambda n: ((fetch or make_fetch()), BASE))
    c = TestClient(app)
    aid = c.post("/analyses", json=body).json()["id"]
    return c, aid


def test_evidence_is_deterministic_complete_and_hash_verifies():
    c, aid = run()
    e1, e2 = c.get(f"/analyses/{aid}/evidence").json(), c.get(f"/analyses/{aid}/evidence").json()
    assert e1 == e2 and e1["integrity"]["hash"] == e2["integrity"]["hash"]
    assert verify_evidence(e1)
    # independent recomputation from the delivered JSON (no server code involved in the hashing step)
    body = {k: v for k, v in e1.items() if k != "integrity"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
    assert hashlib.sha256(raw).hexdigest() == e1["integrity"]["hash"]
    assert e1["observed"]["operation_ids"] == ["1", "2", "3"] and len(e1["observed"]["transaction_hashes"]) == 3
    assert all(o["source_url"].startswith(BASE + "/operations/") for o in e1["observed"]["operations"])
    assert e1["source"]["transaction_url_template"] == BASE + "/transactions/{hash}" and e1["source"]["coverage"] == "complete"
    assert e1["input"]["target"] == BODY["target"] and e1["input"]["start"].startswith("2026-12-02")
    sc = e1["scenario"]
    assert sc["name"] == "controlled_target" and sc["version"] == "0.2.0" and sc["result"]["estimated_total_stroops"] == sum(c["amount_stroops"] for c in sc["intermediate_calculations"]) > 0
    assert sc["intermediate_calculations"][2]["name"] == "capital_opportunity_cost" and sc["rounding"]
    assert sc["assumptions"] and e1["relationships"]["edges"] and e1["versions"]["evidence"] == "1.4"
    assert e1["outgoing"]["status"] == "complete" and e1["outgoing"]["returned_share"] == "0.0000" and e1["coverage_report"]["outgoing"]["status"] == "complete"
    assert any("ledger_range" in u for u in e1["unknown_fields"]) and any("hash detects" in l for l in e1["limitations"])


def test_tampering_breaks_verification_and_key_order_does_not():
    c, aid = run()
    e = c.get(f"/analyses/{aid}/evidence").json()
    tampered = json.loads(json.dumps(e))
    tampered["scenario"]["result"]["estimated_total_stroops"] += 1
    assert not verify_evidence(tampered)
    reordered = {k: e[k] for k in reversed(list(e))}
    assert verify_evidence(reordered) and compute_hash(reordered) == compute_hash(e)


def test_floats_are_rejected_and_unicode_is_canonical():
    with pytest.raises(EvidenceError):
        canonical_bytes({"a": 1.5})
    assert canonical_bytes({"b": "ç", "a": [1, "x"]}) == '{"a":[1,"x"],"b":"ç"}'.encode()


def test_missing_and_unfinished_records():
    c, aid = run()
    assert c.get("/analyses/nope/evidence").status_code == 404
    now = c.app.state.repo.get(aid).created_at
    queued = AnalysisRecord(id="q", created_at=now, updated_at=now, status=AnalysisStatus.COLLECTING, request={})
    with pytest.raises(EvidenceError, match="finished"):
        build_evidence(queued)
    c.app.state.repo._rows["q"] = queued
    assert c.get("/analyses/q/evidence").status_code == 409


def test_failed_and_partial_evidence_are_honest():
    c, aid = run(fetch=make_fetch(fail_payments="HTTP 503"))
    e = c.get(f"/analyses/{aid}/evidence").json()
    assert e["analysis"]["status"] == "failed" and e["observed"] is None and e["scenario"] is None
    assert e["source"]["coverage"] == "failed" and "HTTP 503" in e["source"]["partial_reasons"][0] and verify_evidence(e)
    c, aid = run(fetch=make_fetch(fail_after_first=True))
    e = c.get(f"/analyses/{aid}/evidence").json()
    assert e["analysis"]["status"] == "partial" and e["source"]["coverage"] == "partial" and e["incomplete_reasons"]
    assert e["scenario"]["status"] == "partial_data" and verify_evidence(e)


def test_missing_inputs_evidence_has_no_total():
    c, aid = run({**BODY, "scenario": {}})
    e = c.get(f"/analyses/{aid}/evidence").json()
    assert e["scenario"]["result"]["estimated_total_stroops"] is None and "lock_days" in e["scenario"]["result"]["missing_inputs"]
