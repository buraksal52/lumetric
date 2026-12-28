from datetime import datetime, timezone
from decimal import Decimal

from app.core.costs import ConversionRate, CostParameters, RateOrigin
from app.core.scenarios.controlled_target import Observations, ScenarioParameters, StepKind
from app.core.scenarios.result import ResultStatus, evaluate_scenario
from app.core.scenarios.third_party_target import ThirdPartyParameters, build_third_party_plan, evaluate_third_party
from app.schemas.analysis import Asset, Coverage

NATIVE = Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000)
ISSUED = Observations(asset=Asset(type="credit_alphanum4", code="USDC", issuer="GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"),
                      payment_count=3, unique_payers=2, volume_stroops=100_000_000)
CP = CostParameters(base_fee_stroops_per_operation=100)


def comp(r, name):
    return next(c for c in r.costs.components if c.name == name)


def test_no_fund_return_whole_volume_is_spent():
    r = evaluate_third_party(NATIVE, ThirdPartyParameters(), CP, Coverage.COMPLETE)
    assert r.status is ResultStatus.COMPLETE
    kinds = [s.kind for s in r.plan.steps]
    assert StepKind.RETURN not in kinds and StepKind.CONSOLIDATION not in kinds
    assert r.plan.total_operations == 5 and comp(r, "transaction_fees").amount_stroops == 500
    assert comp(r, "unrecovered_transfers").amount_stroops == 100_000_000
    assert r.estimated_total_stroops == 100_000_500
    assert comp(r, "capital_opportunity_cost").amount_stroops == 0 and r.plan.locked_capital_stroops == 0


def test_zero_recovery_is_a_disclosed_assumption():
    r = evaluate_third_party(NATIVE, ThirdPartyParameters(), CP, Coverage.COMPLETE)
    assert any(a.name == "recovered_fraction_assumed_zero" for a in r.assumptions)
    r2 = evaluate_third_party(NATIVE, ThirdPartyParameters(recovered_fraction=Decimal("0.25")), CP, Coverage.COMPLETE)
    assert comp(r2, "unrecovered_transfers").amount_stroops == 75_000_000
    assert not any(a.name == "recovered_fraction_assumed_zero" for a in r2.assumptions)


def test_costs_far_more_than_controlled_target_for_same_observation():
    third = evaluate_third_party(NATIVE, ThirdPartyParameters(), CP, Coverage.COMPLETE).estimated_total_stroops
    ctrl = evaluate_scenario(NATIVE, ScenarioParameters(lock_days=Decimal(7)),
                             CostParameters(base_fee_stroops_per_operation=100, annual_opportunity_rate=Decimal("0.05")), Coverage.COMPLETE)
    assert third > ctrl.estimated_total_stroops


def test_issued_asset_needs_trustline_count_and_conversion():
    r = evaluate_third_party(ISSUED, ThirdPartyParameters(), CP, Coverage.COMPLETE)
    assert r.status is ResultStatus.MISSING_INPUTS and r.estimated_total_stroops is None
    assert {"payers_needing_trustline", "conversion"} <= set(r.missing_inputs)
    conv = ConversionRate(xlm_per_asset_unit=Decimal("0.5"), origin=RateOrigin.MANUAL, as_of=datetime(2026, 12, 28, tzinfo=timezone.utc))
    r = evaluate_third_party(ISSUED, ThirdPartyParameters(payers_needing_trustline=2), CP.model_copy(update={"conversion": conv}), Coverage.COMPLETE)
    assert r.status is ResultStatus.COMPLETE
    assert comp(r, "unrecovered_transfers").amount_stroops == 50_000_000
    assert r.plan.total_operations == 7 and any("manually" in w for w in r.warnings)


def test_missing_fee_gives_no_total():
    r = evaluate_third_party(NATIVE, ThirdPartyParameters(), CostParameters(), Coverage.COMPLETE)
    assert r.status is ResultStatus.MISSING_INPUTS and r.estimated_total_stroops is None


def test_assumptions_limits_disclosed_and_partial_status():
    r = evaluate_third_party(NATIVE, ThirdPartyParameters(), CP, Coverage.PARTIAL)
    assert r.status is ResultStatus.PARTIAL_DATA and r.feasibility_validated is False
    assert any(a.name == "target_not_controlled" for a in r.assumptions)
    assert any("treated as spent" in l for l in build_third_party_plan(NATIVE, ThirdPartyParameters()).limitations)


def test_empty_observation():
    r = evaluate_third_party(Observations(asset=Asset.native(), payment_count=0, unique_payers=0, volume_stroops=0),
                             ThirdPartyParameters(), CP, Coverage.COMPLETE)
    assert r.estimated_total_stroops == 0 and r.plan.total_operations == 0
