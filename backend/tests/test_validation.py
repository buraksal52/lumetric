import json

import pytest
from fastapi.testclient import TestClient

from app.core.validation import build_validation
from app.main import create_app
from app.storage.repository import InMemoryRepository
from tests.test_api import BASE, BODY, make_fetch


def run(**over):
    c = TestClient(create_app(repo=InMemoryRepository(), fetch_factory=lambda n: (make_fetch(), BASE)))
    aid = c.post("/analyses", json={**BODY, **over}).json()["id"]
    return c, aid


def test_inside_the_tested_conditions_it_is_validated_and_lists_references():
    c, aid = run()
    v = c.get(f"/analyses/{aid}/validation").json()
    assert v["feasibility_validated"] is True and v["not_validated_because"] == []
    refs = v["run"]["plan_transactions"]
    assert len(refs) == 20 and all(len(r["hash"]) == 64 for r in refs) and v["run"]["network"] == "testnet"
    assert sum(r["fee_charged"] for r in refs) == v["run"]["expected"]["fee_stroops"] == v["run"]["observed"]["fee_stroops"] == 2000
    assert v["run"]["probes"]["batching"]["fee_charged"] == 300 and v["not_covered"]
    # the engine's own checklist is not changed by this
    assert c.get(f"/analyses/{aid}").json()["result"]["scenario"]["feasibility_validated"] is False


@pytest.mark.parametrize("over,reason", [
    ({"costs": {"base_fee_stroops_per_operation": 200, "annual_opportunity_rate": "0.05"}}, "not the tested 100"),
    ({"costs": {"annual_opportunity_rate": "0.05"}}, "no base fee"),
    ({"scenario": {"lock_days": "1"}, "costs": {}}, "no base fee"),
])
def test_outside_the_tested_conditions_it_is_not_validated(over, reason):
    c, aid = run(**over)
    v = c.get(f"/analyses/{aid}/validation").json()
    assert v["feasibility_validated"] is False and any(reason in r for r in v["not_validated_because"])


def test_no_result_is_never_validated():
    v = build_validation({})
    assert v["feasibility_validated"] is False and len(v["not_validated_because"]) >= 3


def test_evidence_carries_the_validation_and_stays_verifiable():
    from app.core.evidence import verify_evidence
    c, aid = run()
    ev = c.get(f"/analyses/{aid}/evidence").json()
    assert ev["testnet_validation"]["feasibility_validated"] is True and verify_evidence(ev)
    assert c.get("/analyses/nope/validation").status_code == 404
