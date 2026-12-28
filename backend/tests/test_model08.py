from decimal import Decimal

import pytest

from app.core.costs import CostParameters, compute_costs
from app.core.profiles import PRESETS, STATEMENT, run_profiles
from app.core.scenarios.controlled_target import Observations, ScenarioParameters, build_plan
from app.core.scenarios.result import ScenarioResult, evaluate_scenario
from app.core.sensitivity import run_sensitivity
from app.schemas.analysis import Asset, Coverage
from tests.test_api import BODY
from tests.test_evidence import run


def plan(payers=2):
    return build_plan(Observations(asset=Asset.native(), payment_count=3, unique_payers=payers, volume_stroops=100_000_000),
                      ScenarioParameters(lock_days=Decimal("7")))


def cp(**kw):
    return CostParameters(**{"base_fee_stroops_per_operation": 100, "annual_opportunity_rate": Decimal("0.05"), **kw})


def external(b):
    return next(c for c in b.components if c.name == "external_service")


def test_acquisition_cost_is_payer_accounts_times_price_plus_the_lump_sum():
    base = compute_costs(plan(2), cp())
    with_acq = compute_costs(plan(2), cp(account_acquisition_stroops_per_account=5_000_000))
    assert external(with_acq).amount_stroops == 10_000_000 and with_acq.total_stroops == base.total_stroops + 10_000_000
    assert external(with_acq).inputs["payer_accounts"] == "2" and "payer_accounts x account_acquisition" in external(with_acq).formula
    both = compute_costs(plan(3), cp(account_acquisition_stroops_per_account=5_000_000, external_service_stroops=700))
    assert external(both).amount_stroops == 15_000_700 and external(both).intermediate["account_acquisition_stroops"] == "15000000"
    assert sum(c.amount_stroops for c in both.components) == both.total_stroops    # nothing counted twice


def test_not_provided_and_zero_are_both_disclosed():
    missing = compute_costs(plan(), cp())
    assert "account_acquisition" in missing.assumed_zero and any("Zero assumed for" in w and "account_acquisition" in w for w in missing.warnings)
    zero = compute_costs(plan(), cp(account_acquisition_stroops_per_account=0))
    assert external(zero).amount_stroops == 0 and "account_acquisition" not in zero.assumed_zero
    assert any("zero as stated" in w for w in zero.warnings)
    lump_missing = compute_costs(plan(), cp(account_acquisition_stroops_per_account=1))
    assert "external_service" in lump_missing.assumed_zero and "lump sum was not provided" in external(lump_missing).note


def result(**kw):
    return evaluate_scenario(Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000),
                             ScenarioParameters(lock_days=Decimal("7")), cp(**kw), Coverage.COMPLETE)


def test_scenario_versions_are_bumped_and_older_results_are_not_comparable():
    r = result()
    assert r.scenario_version == "0.2.0"
    old = r.model_copy(update={"scenario_version": "0.1.0"})
    with pytest.raises(ValueError, match="same scenario version|scenario version"):
        run_sensitivity(old, {"base_fee_stroops_per_operation": 200})
    with pytest.raises(ValueError):
        run_profiles(old)


def test_comparison_blocks_across_scenario_versions():
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.storage.repository import InMemoryRepository
    from tests.test_api import BASE, make_fetch

    repo = InMemoryRepository()
    c = TestClient(create_app(repo=repo, fetch_factory=lambda n: (make_fetch(), BASE)))
    a = c.post("/analyses", json=BODY).json()["id"]
    b = c.post("/analyses", json={**BODY, "start": "2026-12-02T00:00:00Z", "end": "2026-12-04T00:00:00Z"}).json()["id"]
    assert c.post("/analyses/compare", json={"left_id": a, "right_id": b}).json()["estimates_comparable"]
    rec = repo.get(a)
    sc = {**rec.result["scenario"], "scenario_version": "0.1.0"}
    repo.set_result(a, {**rec.result, "scenario": sc})
    out = c.post("/analyses/compare", json={"left_id": a, "right_id": b}).json()
    assert not out["estimates_comparable"] and any(i["code"] == "different_scenario_version" and i["severity"] == "blocking" for i in out["issues"])
    assert c.post(f"/analyses/{a}/sensitivity", json={"changes": {"base_fee_stroops_per_operation": 200}}).status_code == 422
    assert c.get(f"/analyses/{a}/profiles").status_code == 409


def test_profiles_reproduce_manual_sensitivity_runs():
    r = result()
    out = run_profiles(r)
    assert [p["name"] for p in out["profiles"]] == ["low", "base", "high"] and out["scenario_version"] == "0.2.0"
    for row, preset in zip(out["profiles"], PRESETS):
        manual = run_sensitivity(r, dict(preset["changes"]))
        assert row["estimated_total_stroops"] == manual.new.estimated_total_stroops and row["delta_stroops"] == manual.delta_stroops
        assert row["changes"] == preset["changes"] and row["status"] == manual.new.status.value
    totals = [p["estimated_total_stroops"] for p in out["profiles"]]
    assert totals == sorted(totals) and totals[0] < totals[-1]
    assert out["statement"] == STATEMENT and "reward size, not the fee level" in STATEMENT
    assert "not market data" in out["note"]
    assert r.estimated_total_stroops == result().estimated_total_stroops          # the original is untouched


def test_missing_inputs_give_profiles_without_totals():
    r = evaluate_scenario(Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100), ScenarioParameters(),
                          CostParameters(), Coverage.COMPLETE)
    out = run_profiles(r)
    assert out["original_total_stroops"] is None
    assert all(p["delta_stroops"] is None for p in out["profiles"])


def test_api_accepts_the_parameter_and_serves_profiles():
    c, aid = run()
    body = {**BODY, "costs": {**BODY["costs"], "account_acquisition_stroops_per_account": 2_000_000}}
    c2, aid2 = run(body)
    rec = c2.get(f"/analyses/{aid2}").json()["result"]["scenario"]
    assert rec["cost_parameters"]["account_acquisition_stroops_per_account"] == 2_000_000
    ext = next(x for x in rec["costs"]["components"] if x["name"] == "external_service")
    assert ext["amount_stroops"] == 2_000_000 * 2           # two payer addresses in the fixture
    r = c.get(f"/analyses/{aid}/profiles")
    assert r.status_code == 200 and len(r.json()["profiles"]) == 3 and r.json()["analysis_id"] == aid
    assert c.get("/analyses/nope/profiles").status_code == 404
    assert c.post(f"/analyses/{aid}/sensitivity", json={"changes": {"account_acquisition_stroops_per_account": 1}}).status_code == 200
