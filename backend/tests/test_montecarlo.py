from decimal import Decimal

import pytest

from app.core.costs import CostParameters
from app.core.montecarlo import MAX_SAMPLES, default_distributions, run_monte_carlo
from app.core.profiles import run_profiles
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.result import evaluate_scenario
from app.schemas.analysis import Asset, Coverage
from tests.test_evidence import run


def result(**kw):
    cp = CostParameters(**{"base_fee_stroops_per_operation": 100, "annual_opportunity_rate": Decimal("0.05"),
                           "account_acquisition_stroops_per_account": 10_000_000, **kw})
    return evaluate_scenario(Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000),
                             ScenarioParameters(lock_days=Decimal("7")), cp, Coverage.COMPLETE)


def test_same_seed_gives_the_same_result_and_another_seed_differs():
    r = result()
    a, b = run_monte_carlo(r, seed=7, samples=200), run_monte_carlo(r, seed=7, samples=200)
    assert a == b
    c = run_monte_carlo(r, seed=8, samples=200)
    assert c["percentiles"] != a["percentiles"] or c["mean_stroops"] != a["mean_stroops"]
    assert a["seed"] == 7 and a["samples"] == 200 and a["distributions"] == {
        k: {**v, "kind": "uniform"} for k, v in sorted(default_distributions().items())}


def test_range_lies_between_the_low_and_high_profiles_and_is_ordered():
    r = result()
    out = run_monte_carlo(r, seed=1, samples=500)
    prof = {p["name"]: p["estimated_total_stroops"] for p in run_profiles(r)["profiles"]}
    assert prof["low"] <= out["min_stroops"] <= out["percentiles"]["p5"] <= out["percentiles"]["p50"] <= out["percentiles"]["p95"] <= out["max_stroops"] <= prof["high"]
    assert out["samples_with_estimate"] == 500 and out["samples_without_estimate"] == 0
    assert isinstance(out["mean_stroops"], int) and "not a probability" in out["statement"]


def test_degenerate_bounds_give_one_value_and_a_custom_distribution_is_recorded():
    r = result()
    out = run_monte_carlo(r, {"base_fee_stroops_per_operation": {"low": 100, "high": 100}}, seed=3, samples=20)
    assert out["min_stroops"] == out["max_stroops"] == r.estimated_total_stroops
    assert out["distributions"] == {"base_fee_stroops_per_operation": {"kind": "uniform", "low": "100", "high": "100"}}


@pytest.mark.parametrize("dists, samples", [
    ({"lock_days": {"low": 1, "high": 2}}, 10), ({"annual_opportunity_rate": {"low": 2, "high": 1}}, 10),
    ({"base_fee_stroops_per_operation": {"low": 1.5, "high": 3}}, 10), ({"annual_opportunity_rate": {"kind": "normal", "low": 0, "high": 1}}, 10),
    ({"annual_opportunity_rate": {"low": "x", "high": 1}}, 10), ({"annual_opportunity_rate": {"low": 0, "high": 1}}, 0),
    ({"annual_opportunity_rate": {"low": 0, "high": 1}}, MAX_SAMPLES + 1)])
def test_invalid_input_is_rejected(dists, samples):
    with pytest.raises(ValueError):
        run_monte_carlo(result(), dists, samples=samples)


def test_missing_inputs_not_covered_by_the_distributions_give_no_range_not_zero():
    r = result(annual_opportunity_rate=None)
    out = run_monte_carlo(r, {"base_fee_stroops_per_operation": {"low": 100, "high": 200}}, samples=10)
    assert out["samples_with_estimate"] == 0 and out["percentiles"] is None and out["min_stroops"] is None
    full = run_monte_carlo(r, samples=10)       # defaults also sample the missing rate, so a range exists
    assert full["samples_with_estimate"] == 10


def test_api_endpoint_and_errors():
    c, aid = run()
    d = c.get(f"/analyses/{aid}/monte-carlo/defaults").json()
    assert d["seed"] == 0 and "annual_opportunity_rate" in d["distributions"]
    a = c.post(f"/analyses/{aid}/monte-carlo", json={"seed": 5, "samples": 100})
    assert a.status_code == 200
    assert a.json() == c.post(f"/analyses/{aid}/monte-carlo", json={"seed": 5, "samples": 100}).json()
    assert c.post(f"/analyses/{aid}/monte-carlo", json={"samples": 0}).status_code == 422
    assert c.post(f"/analyses/{aid}/monte-carlo", json={"distributions": {"lock_days": {"low": 1, "high": 2}}}).status_code == 422
    assert c.post("/analyses/nope/monte-carlo", json={}).status_code == 404
    assert c.get("/analyses/nope/monte-carlo/defaults").status_code == 404
