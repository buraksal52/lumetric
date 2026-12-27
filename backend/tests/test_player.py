from datetime import datetime, timezone
from decimal import Decimal

from app.core.costs import CostParameters
from app.core.player import build_player
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.result import evaluate_scenario
from app.schemas.analysis import Asset, Coverage
from tests.test_api import BODY, client, make_fetch

ISS = Asset(type="credit_alphanum4", code="USDC", issuer="GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5")


def result(obs, cp=None, sp=None):
    return evaluate_scenario(obs, sp or ScenarioParameters(lock_days=Decimal(7), payers_needing_trustline=2),
                             cp or CostParameters(base_fee_stroops_per_operation=100, annual_opportunity_rate=Decimal("0.05")),
                             Coverage.COMPLETE).model_dump(mode="json")


def test_native_steps_ordered_cumulative_and_hypothetical():
    p = build_player(result(Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000)))
    assert [s["index"] for s in p["steps"]] == [1, 2, 3, 4]
    assert [s["kind"] for s in p["steps"]] == ["funding", "payment", "return", "consolidation"]
    assert [s["cumulative_operations"] for s in p["steps"]] == [2, 5, 8, 10]
    assert [s["cumulative_fee_stroops"] for s in p["steps"]] == [200, 500, 800, 1000]
    assert all(s["hypothetical"] and s["opportunity_cost"] == "not_available_per_step" for s in p["steps"])
    assert p["observed_transactions_included"] is False and p["totals"]["fee_stroops"] == 1000
    assert p["totals"]["operations"] == p["steps"][-1]["cumulative_operations"] and "hypothetical" in p["notice"]


def test_missing_fee_gives_unknown_cumulative_fee_not_zero():
    p = build_player(result(Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000), cp=CostParameters()))
    assert all(s["cumulative_fee_stroops"] is None and "unknown" in s["cumulative_fee_note"] for s in p["steps"])
    assert p["totals"]["fee_stroops"] is None and p["totals"]["estimated_total_stroops"] is None


def test_issued_asset_has_trustline_step_and_asset_label():
    p = build_player(result(Observations(asset=ISS, payment_count=3, unique_payers=2, volume_stroops=100_000_000)))
    assert p["steps"][0]["kind"] == "trustline_setup" and p["steps"][0]["amount_asset"] is None
    assert p["steps"][1]["amount_asset"] == ISS.key


def test_zero_payments_has_no_steps():
    p = build_player(result(Observations(asset=Asset.native(), payment_count=0, unique_payers=0, volume_stroops=0)))
    assert p["steps"] == [] and p["step_count"] == 0


def test_no_scenario_gives_none():
    assert build_player(None) is None


def test_plan_endpoint_and_evidence_match_stored_plan():
    c, _ = client(make_fetch())
    aid = c.post("/analyses", json=BODY).json()["id"]
    plan = c.get(f"/analyses/{aid}/plan").json()
    rec = c.get(f"/analyses/{aid}").json()
    assert plan["analysis_id"] == aid and plan["totals"]["operations"] == rec["result"]["scenario"]["plan"]["total_operations"]
    assert plan["totals"]["estimated_total_stroops"] == rec["result"]["scenario"]["estimated_total_stroops"]
    assert c.get(f"/analyses/{aid}/evidence").json()["scenario_player"]["steps"] == plan["steps"]
    assert c.get("/analyses/nope/plan").status_code == 404


def test_plan_endpoint_409_without_scenario():
    c, _ = client(make_fetch(fail_payments="Horizon 404"))
    aid = c.post("/analyses", json=BODY).json()["id"]
    assert c.get(f"/analyses/{aid}/plan").status_code == 409
