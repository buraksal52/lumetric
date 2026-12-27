from decimal import Decimal

import pytest

from app.core.scenarios.controlled_target import (Basis, Observations, ScenarioParameters, StepKind, build_plan,
                                                  payment_amounts)
from app.schemas.analysis import Asset

ISS = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
FULL = ScenarioParameters(lock_days=Decimal("7"))


def obs(p, n, v, asset=None):
    return Observations(asset=asset or Asset.native(), payment_count=p, unique_payers=n, volume_stroops=v)


def test_small_example_matches_observations_exactly():
    plan = build_plan(obs(3, 2, 100_000_000), FULL)          # 10 XLM, 3 payments, 2 payers
    assert payment_amounts(3, 100_000_000) == [33333334, 33333333, 33333333]
    assert (plan.reproduced.payment_count, plan.reproduced.unique_payers, plan.reproduced.volume_stroops) == (3, 2, 100_000_000)
    by = {s.kind: s for s in plan.steps}
    assert by[StepKind.PAYMENT].amount_stroops == 100_000_000 and by[StepKind.PAYMENT].operation_count == 3
    assert by[StepKind.RETURN].operation_count == 3
    # payer0 pays amounts[0], amounts[2]; payer1 pays amounts[1] -> floats 33333334 + 33333333
    assert plan.locked_capital_stroops == 66666667 and by[StepKind.FUNDING].amount_stroops == 66666667
    assert plan.total_operations == 2 + 3 + 3 + 2 and plan.missing_parameters == ()


def test_observations_and_assumptions_are_separate_and_no_minimum_claim():
    plan = build_plan(obs(3, 2, 100_000_000), FULL)
    assert all(a.basis is Basis.ASSUMED for a in plan.assumptions)
    assert {a.name for a in plan.assumptions} >= {"controls_target", "controls_payers", "funds_return_possible"}
    assert any("not a proven global minimum" in l for l in plan.limitations)
    assert all(s.basis is not Basis.OBSERVED for s in plan.steps)             # plan steps are never observed events
    assert any(f.item.startswith("Plan executed") and f.status == "unverified" for f in plan.feasibility)
    assert plan.observations.payment_count == 3                              # observation kept separately


def test_issued_asset_needs_trustline_parameter():
    usdc = Asset.issued("USDC", ISS)
    plan = build_plan(obs(4, 2, 400, usdc), ScenarioParameters(lock_days=Decimal(1)))
    assert plan.missing_parameters == ("payers_needing_trustline",)
    assert StepKind.TRUSTLINE_SETUP not in {s.kind for s in plan.steps}
    plan = build_plan(obs(4, 2, 400, usdc), ScenarioParameters(lock_days=Decimal(1), payers_needing_trustline=2))
    assert plan.missing_parameters == () and plan.steps[0].kind is StepKind.TRUSTLINE_SETUP and plan.steps[0].operation_count == 2
    assert build_plan(obs(4, 2, 400), ScenarioParameters(lock_days=Decimal(1))).missing_parameters == ()   # native: none


def test_missing_lock_days_and_consolidation_toggle():
    plan = build_plan(obs(2, 2, 10), ScenarioParameters(consolidate_at_end=False))
    assert plan.missing_parameters == ("lock_days",)
    assert StepKind.CONSOLIDATION not in {s.kind for s in plan.steps} and plan.total_operations == 2 + 2 + 2


def test_zero_payments_gives_empty_plan_and_invalid_observations_rejected():
    plan = build_plan(obs(0, 0, 0), FULL)
    assert plan.steps == () and plan.total_operations == 0 and plan.locked_capital_stroops == 0
    for bad in [(0, 1, 0), (0, 0, 5), (3, 4, 100), (3, 0, 100), (3, 1, 2)]:
        with pytest.raises(ValueError):
            build_plan(obs(*bad), FULL)


def test_plan_is_deterministic_and_amounts_sum_exactly():
    a = build_plan(obs(1000, 7, 9_223_372_036_854_775_807), FULL)
    b = build_plan(obs(1000, 7, 9_223_372_036_854_775_807), FULL)
    assert a == b and sum(payment_amounts(1000, 9_223_372_036_854_775_807)) == 9_223_372_036_854_775_807
    assert build_plan(obs(5, 5, 5), FULL).locked_capital_stroops == 5      # 1 stroop each, one payer per payment
