from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.core.evidence import verify_evidence
from app.main import create_app
from app.stellar.horizon_client import HorizonError
from app.stellar.network_params import NetworkParametersError, fetch_network_parameters
from app.storage.repository import InMemoryRepository
from tests.test_api import BASE, BODY, make_fetch
from tests.test_attest_endpoint import FakeSoroban, env, post  # noqa: F401  (env is a pytest fixture)

LEDGER = {"_embedded": {"records": [{"sequence": 123456, "closed_at": "2026-12-28T10:00:05Z", "base_fee_in_stroops": 200, "base_reserve_in_stroops": 5000000}]}}
NOW = datetime(2026, 12, 28, 10, 0, 30, tzinfo=timezone.utc)


def with_ledgers(fail=None):
    inner = make_fetch()
    calls = []

    def fetch(url):
        if "/ledgers" in url:
            calls.append(url)
            if fail:
                raise HorizonError(fail)
            return LEDGER
        return inner(url)
    fetch.calls = calls
    return fetch


def run(fetch, **over):
    app = create_app(repo=InMemoryRepository(), fetch_factory=lambda n: (fetch, BASE))
    c = TestClient(app)
    body = {**BODY, **over}
    return c, c.post("/analyses", json=body).json()["id"]


def result(c, aid):
    return c.get(f"/analyses/{aid}").json()["result"]


def test_fetch_parses_the_latest_ledger_and_records_its_source():
    out = fetch_network_parameters(lambda url: LEDGER, BASE, NOW)
    assert out == {"base_fee_stroops": 200, "base_reserve_stroops": 5000000, "source_url": BASE + "/ledgers?order=desc&limit=1",
                   "fetched_at": NOW.isoformat(), "ledger_sequence": 123456, "ledger_closed_at": "2026-12-28T10:00:05Z"}


@pytest.mark.parametrize("payload", [{}, {"_embedded": {"records": []}}, {"_embedded": {"records": [{"sequence": 1}]}}])
def test_malformed_payload_is_an_error_not_a_guess(payload):
    with pytest.raises(NetworkParametersError):
        fetch_network_parameters(lambda url: payload, BASE, NOW)


def test_fetched_fee_is_used_and_labelled_when_none_was_given():
    f = with_ledgers()
    c, aid = run(f, costs={"annual_opportunity_rate": "0.05"}, use_network_parameters=True)
    r = result(c, aid)
    np_ = r["network_parameters"]
    assert np_["requested"] and np_["error"] is None and np_["fetched"]["ledger_sequence"] == 123456
    assert np_["base_fee_stroops_per_operation"] == {"value": 200, "origin": "fetched"}
    assert np_["base_reserve_stroops"] == {"value": 5000000, "origin": "fetched"}
    assert r["scenario"]["cost_parameters"]["base_fee_stroops_per_operation"] == 200 and r["scenario"]["status"] == "complete"
    fees = next(x for x in r["scenario"]["costs"]["components"] if x["name"] == "transaction_fees")
    assert fees["inputs"]["base_fee_stroops_per_operation"] == "200"
    assert f.calls == [BASE + "/ledgers?order=desc&limit=1"]
    ev = c.get(f"/analyses/{aid}/evidence").json()
    assert ev["network_parameters"] == np_ and verify_evidence(ev)
    assert c.get(f"/analyses/{aid}").json()["request"]["costs"]["base_fee_stroops_per_operation"] is None   # what you asked is kept as asked


def test_a_value_you_gave_stays_manual():
    c, aid = run(with_ledgers(), use_network_parameters=True)
    np_ = result(c, aid)["network_parameters"]
    assert np_["base_fee_stroops_per_operation"]["origin"] == "manual" and np_["base_fee_stroops_per_operation"]["value"] == 100
    assert "network's current base fee is 200" in np_["base_fee_stroops_per_operation"]["note"]
    assert result(c, aid)["scenario"]["cost_parameters"]["base_fee_stroops_per_operation"] == 100


def test_fetch_failure_is_recorded_and_nothing_is_invented():
    c, aid = run(with_ledgers(fail="boom"), costs={"annual_opportunity_rate": "0.05"}, use_network_parameters=True)
    rec = c.get(f"/analyses/{aid}").json()
    np_ = rec["result"]["network_parameters"]
    assert rec["status"] == "partial" and np_["error"] and "boom" in np_["error"] and np_["fetched"] is None
    assert np_["base_fee_stroops_per_operation"] == {"value": None, "origin": "not_provided"}
    assert "base_fee_stroops_per_operation" in rec["result"]["scenario"]["missing_inputs"]
    assert any("network parameters could not be fetched" in r for r in rec["result"]["incomplete_reasons"])


def test_without_the_flag_nothing_is_fetched():
    f = with_ledgers()
    c, aid = run(f)
    np_ = result(c, aid)["network_parameters"]
    assert f.calls == [] and not np_["requested"] and np_["base_fee_stroops_per_operation"]["origin"] == "manual"
    assert np_["base_reserve_stroops"] == {"value": None, "origin": "not_fetched"}


def test_public_network_analysis_is_read_only_and_cannot_be_attested(env):  # noqa: F811
    soroban = FakeSoroban()
    app = create_app(repo=InMemoryRepository(), fetch_factory=lambda n: (with_ledgers(), BASE), soroban_factory=lambda url: soroban)
    c = TestClient(app)
    aid = c.post("/analyses", json={**BODY, "network": "public"}).json()["id"]
    assert c.get(f"/analyses/{aid}").json()["request"]["network"] == "public"
    r = post(c, aid)
    assert r.status_code == 422 and "Testnet-only" in r.json()["detail"] and soroban.sent == []
    t = c.post("/analyses", json=BODY).json()["id"]
    assert post(c, t).status_code == 200      # the Testnet analysis still goes through


def test_label_is_kept_with_the_request_and_in_the_evidence_input():
    c, aid = run(with_ledgers(), label="SYNTHETIC DEMO DATA")
    assert c.get(f"/analyses/{aid}").json()["request"]["label"] == "SYNTHETIC DEMO DATA"
    assert c.get(f"/analyses/{aid}/evidence").json()["input"]["label"] == "SYNTHETIC DEMO DATA"
    assert c.post("/analyses", json={**BODY, "label": "x" * 161}).status_code == 422
