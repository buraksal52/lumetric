from decimal import Decimal

from app.core.costs import CostParameters
from app.core.plan_comparison import compare_plans, evaluate_plans
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.new_account import NewAccountParameters
from app.core.scenarios.result import evaluate_scenario
from app.core.scenarios.sponsored_fee import SponsorParameters
from app.core.scenarios.third_party_target import ThirdPartyParameters
from app.schemas.analysis import Asset, Coverage

OBS = Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000)
CP = CostParameters(base_fee_stroops_per_operation=100, annual_opportunity_rate=Decimal("0.05"))
CT = ScenarioParameters(lock_days=Decimal(7))
NA = NewAccountParameters(base_reserve_stroops=5_000_000, lock_days=Decimal(7))
TP = ThirdPartyParameters()


def row(c, name):
    return next(r for r in c["rows"] if r["plan"] == name)


def test_all_four_compared_rows_carry_required_fields():
    c = evaluate_plans(OBS, Coverage.COMPLETE, CP, controlled=CT, sponsored=(CT, SponsorParameters(sponsor_access=True)), new_account=NA, third_party=TP)
    assert [r["plan"] for r in c["rows"]] == ["controlled_target", "sponsored_fee", "new_account", "third_party_target"]
    for r in c["rows"]:
        assert {"version", "cost_stroops", "unit", "data_coverage", "assumptions", "validation", "missing_inputs", "status"} <= set(r)
        assert r["validation"] in ("unverified", "unvalidated")
    assert row(c, "sponsored_fee")["cost_meaning"] == "actor_cost_excluding_sponsor_paid_fees"


def test_sponsored_row_is_not_ranked_against_totals():
    c = evaluate_plans(OBS, Coverage.COMPLETE, CP, controlled=CT, sponsored=(CT, SponsorParameters(sponsor_access=True)), new_account=NA, third_party=TP)
    assert "sponsored_fee" not in c["comparable_plans"]
    assert any(n["plan"] == "sponsored_fee" and "not a total cost" in n["reason"] for n in c["not_comparable"])
    low = c["lowest_among_compared"]
    assert low["plan"] == "controlled_target" and set(low["among"]) == {"controlled_target", "new_account", "third_party_target"}
    assert "not the lowest possible" in c["statement"] and "among the compared plans only" in low["statement"]


def test_missing_parameter_plan_shows_no_cost_and_is_excluded():
    c = evaluate_plans(OBS, Coverage.COMPLETE, CP, controlled=CT, new_account=NewAccountParameters(lock_days=Decimal(7)), third_party=TP)
    na = row(c, "new_account")
    assert na["cost_stroops"] is None and "base_reserve_stroops" in na["missing_inputs"] and na["status"] == "missing_inputs"
    assert "new_account" not in c["comparable_plans"]
    assert any(n["plan"] == "new_account" and "no cost reported" in n["reason"] for n in c["not_comparable"])


def test_single_comparable_plan_names_no_lowest():
    c = evaluate_plans(OBS, Coverage.COMPLETE, CP, controlled=CT)
    assert c["lowest_among_compared"] is None and "Fewer than two" in c["note_if_no_lowest"]
    assert set(c["not_evaluated"]) == {"sponsored_fee", "new_account", "third_party_target"}


def test_different_observation_or_coverage_is_not_comparable():
    other = Observations(asset=Asset.native(), payment_count=4, unique_payers=2, volume_stroops=100_000_000)
    a = evaluate_scenario(OBS, CT, CP, Coverage.COMPLETE)
    b = evaluate_scenario(other, CT, CP, Coverage.COMPLETE)
    c = compare_plans([a, b])
    assert c["lowest_among_compared"] is None and "different observation" in c["not_comparable"][0]["reason"]
    d = compare_plans([a, evaluate_scenario(OBS, CT, CP, Coverage.PARTIAL)])
    assert d["lowest_among_compared"] is None and "data coverage" in d["not_comparable"][0]["reason"]


def test_deterministic_and_nothing_invented_for_third_party_cost_magnitude():
    c1 = evaluate_plans(OBS, Coverage.COMPLETE, CP, controlled=CT, third_party=TP)
    c2 = evaluate_plans(OBS, Coverage.COMPLETE, CP, controlled=CT, third_party=TP)
    assert c1 == c2
    assert row(c1, "third_party_target")["cost_stroops"] > row(c1, "controlled_target")["cost_stroops"]
