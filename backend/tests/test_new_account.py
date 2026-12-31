from decimal import Decimal

import pytest

from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import Observations, StepKind
from app.core.scenarios.new_account import (NewAccountParameters, build_new_account_plan, evaluate_new_account,
                                            reserve_summary)
from app.core.scenarios.result import ResultStatus
from app.schemas.analysis import Asset, Coverage

NATIVE = Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000)
ISSUED = Observations(asset=Asset(type="credit_alphanum4", code="USDC", issuer="GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"),
                      payment_count=3, unique_payers=2, volume_stroops=100_000_000)
CP = CostParameters(base_fee_stroops_per_operation=100, annual_opportunity_rate=Decimal("0.05"))
RES = 5_000_000


def params(**kw):
    return NewAccountParameters(**{"base_reserve_stroops": RES, "lock_days": Decimal(7), **kw})


def comp(r, name):
    return next(c for c in r.costs.components if c.name == name)


def test_reserve_summary_native_and_issued():
    s = reserve_summary(NATIVE, params())
    assert (s.accounts, s.reserve_per_account_stroops, s.total_reserve_stroops) == (2, 2 * RES, 4 * RES)
    s = reserve_summary(ISSUED, params())
    assert s.reserve_per_account_stroops == 3 * RES and s.total_reserve_stroops == 6 * RES


def test_merge_makes_reserve_recoverable_only_opportunity_cost_counts():
    r = evaluate_new_account(NATIVE, params(), CP, Coverage.COMPLETE)
    assert r.status is ResultStatus.COMPLETE
    names = [c.name for c in r.costs.components]
    assert "reserve_opportunity_cost" in names and "reserve_nonrecoverable" not in names
    # 20,000,000 x 0.05 x 7 / 365 = 19178.08 -> 19178
    assert comp(r, "reserve_opportunity_cost").amount_stroops == 19178
    assert r.costs.total_stroops == sum(c.amount_stroops for c in r.costs.components)
    kinds = [s.kind for s in r.plan.steps]
    assert kinds[0] is StepKind.CREATE_ACCOUNT and kinds[-1] is StepKind.ACCOUNT_MERGE
    # ops: create 2 + funding 2 + pay 3 + return 3 + consolidate 2 + merge 2
    assert r.plan.total_operations == 14 and comp(r, "transaction_fees").amount_stroops == 1400


def test_no_merge_reserve_is_nonrecoverable_in_full():
    r = evaluate_new_account(NATIVE, params(merge_at_end=False), CP, Coverage.COMPLETE)
    assert comp(r, "reserve_nonrecoverable").amount_stroops == 4 * RES
    assert "reserve_opportunity_cost" not in [c.name for c in r.costs.components]
    assert StepKind.ACCOUNT_MERGE not in [s.kind for s in r.plan.steps]
    assert r.plan.total_operations == 12


def test_issued_asset_adds_trustlines_and_removal():
    r = evaluate_new_account(ISSUED, params(), CP.model_copy(update={"conversion": None}), Coverage.COMPLETE)
    assert r.status is ResultStatus.MISSING_INPUTS and "conversion" in r.missing_inputs and r.estimated_total_stroops is None
    kinds = [s.kind for s in r.plan.steps]
    assert kinds.count(StepKind.TRUSTLINE_SETUP) == 1 and StepKind.TRUSTLINE_REMOVAL in kinds
    # create 2 + trust 2 + fund 2 + pay 3 + return 3 + consolidate 2 + remove 2 + merge 2
    assert r.plan.total_operations == 18


def test_missing_reserve_gives_no_total_not_zero():
    r = evaluate_new_account(NATIVE, NewAccountParameters(lock_days=Decimal(7)), CP, Coverage.COMPLETE)
    assert r.status is ResultStatus.MISSING_INPUTS and "base_reserve_stroops" in r.missing_inputs
    assert r.estimated_total_stroops is None


def test_missing_rate_blocks_recoverable_reserve_cost():
    r = evaluate_new_account(NATIVE, params(), CostParameters(base_fee_stroops_per_operation=100), Coverage.COMPLETE)
    assert r.status is ResultStatus.MISSING_INPUTS and "annual_opportunity_rate" in r.missing_inputs


def test_merge_requires_consolidation():
    with pytest.raises(ValueError):
        build_new_account_plan(NATIVE, params(consolidate_at_end=False))


def test_assumptions_and_feasibility_are_disclosed():
    r = evaluate_new_account(NATIVE, params(), CP, Coverage.COMPLETE)
    assert r.feasibility_validated is False
    assert any(a.name == "minimum_balance_rule" and a.basis.value == "protocol_unverified" for a in r.assumptions)
    assert not any(a.name == "controls_payers" for a in r.assumptions)


def test_partial_data_status_carried():
    assert evaluate_new_account(NATIVE, params(), CP, Coverage.PARTIAL).status is ResultStatus.PARTIAL_DATA


def test_merge_fee_buffer_finding_from_testnet_is_stated():
    r = evaluate_new_account(NATIVE, params(), CP, Coverage.COMPLETE)
    assert any("tx_insufficient_balance" in a.statement for a in r.assumptions if a.name == "fees_inside_fee_component")
    assert any("fails at exactly the minimum balance" in f.note for f in r.plan.feasibility)
