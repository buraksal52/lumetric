from datetime import datetime, timezone
from decimal import Decimal

from app.core.costs import ConversionRate, CostParameters, RateOrigin, compute_costs
from app.core.scenarios.controlled_target import Observations, ScenarioParameters, build_plan
from app.schemas.analysis import Asset

ISS = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"


def plan(p=3, n=2, v=100_000_000, days="7", asset=None, trust=None):
    return build_plan(Observations(asset=asset or Asset.native(), payment_count=p, unique_payers=n, volume_stroops=v),
                      ScenarioParameters(lock_days=None if days is None else Decimal(days), payers_needing_trustline=trust))


def cp(**kw):
    base = dict(base_fee_stroops_per_operation=100, annual_opportunity_rate=Decimal("0.05"))
    base.update(kw)
    return CostParameters(**base)


def comp(b, name):
    return next(c for c in b.components if c.name == name)


def test_fixture_native_calculation_with_intermediates():
    b = compute_costs(plan(), cp())                 # 10 ops, floats 66666667 stroops, 7 days, 5%
    assert comp(b, "transaction_fees").amount_stroops == 1000
    # 66666667 * 0.05 * 7 / 365 = 63926.94... -> 63927 (half-up)
    exact = Decimal(66666667) * Decimal("0.05") * 7 / 365
    assert comp(b, "capital_opportunity_cost").amount_stroops == int(exact.quantize(Decimal(1), rounding="ROUND_HALF_UP")) == 63927
    assert comp(b, "capital_opportunity_cost").intermediate["in_asset_stroops_exact"] == str(exact)
    assert b.total_stroops == 1000 + 0 + 63927 + 0 and b.unit == "XLM"
    assert b.assumed_zero == ("other_nonrecoverable", "account_acquisition", "external_service") and b.missing_critical == ()


def test_recoverable_principal_is_not_an_expense():
    b = compute_costs(plan(), cp(annual_opportunity_rate=Decimal(0)))
    assert comp(b, "capital_opportunity_cost").amount_stroops == 0
    assert b.total_stroops == 1000                  # only fees; 6.6666667 XLM floats are not counted


def test_no_double_counting_and_user_amounts_added_once():
    b = compute_costs(plan(), cp(other_nonrecoverable_stroops=500, external_service_stroops=700))
    assert b.total_stroops == 1000 + 500 + 63927 + 700 and b.assumed_zero == ("account_acquisition",)
    assert sum(c.amount_stroops for c in b.components) == b.total_stroops


def test_missing_critical_inputs_are_none_not_zero():
    b = compute_costs(plan(days=None), CostParameters())
    assert b.total_stroops is None
    assert set(b.missing_critical) == {"base_fee_stroops_per_operation", "annual_opportunity_rate", "lock_days"}
    assert comp(b, "transaction_fees").amount_stroops is None and comp(b, "capital_opportunity_cost").amount_stroops is None


def test_issued_asset_requires_conversion_and_flags_manual_rate():
    pl = plan(asset=Asset.issued("USDC", ISS), trust=2)
    b = compute_costs(pl, cp())
    assert b.missing_critical == ("conversion",) and b.total_stroops is None
    conv = ConversionRate(xlm_per_asset_unit=Decimal("8"), origin=RateOrigin.MANUAL, as_of=datetime(2026, 12, 27, tzinfo=timezone.utc))
    b = compute_costs(pl, cp(conversion=conv))
    exact = Decimal(66666667) * Decimal("0.05") * 7 / 365 * 8
    assert comp(b, "capital_opportunity_cost").amount_stroops == int(exact.quantize(Decimal(1), rounding="ROUND_HALF_UP"))
    assert any("entered manually" in w for w in b.warnings) and b.total_stroops is not None
    assert comp(b, "transaction_fees").amount_stroops == pl.total_operations * 100      # trustline ops included


def test_rounding_boundary_half_up():
    # locked 1 stroop(native, 1 payment): 1 * 0.5 * 1 / 365 etc. -> choose values giving exactly x.5
    pl = plan(p=1, n=1, v=10, days="1")             # float 10 stroops
    b = compute_costs(pl, cp(annual_opportunity_rate=Decimal("0.0365")))   # 10 * 0.0365 * 1 / 365 = 0.001 -> 0
    assert comp(b, "capital_opportunity_cost").amount_stroops == 0
    b = compute_costs(pl, cp(annual_opportunity_rate=Decimal("18.25")))    # 10 * 18.25 / 365 = 0.5 -> 1 (half-up)
    assert comp(b, "capital_opportunity_cost").amount_stroops == 1


def test_monotonicity():
    pl = plan()
    base = compute_costs(pl, cp()).total_stroops
    assert compute_costs(pl, cp(base_fee_stroops_per_operation=200)).total_stroops > base
    assert compute_costs(pl, cp(annual_opportunity_rate=Decimal("0.10"))).total_stroops > base
    assert compute_costs(plan(days="14"), cp()).total_stroops > base
    assert compute_costs(plan(v=200_000_000), cp()).total_stroops >= base            # more locked capital
    # fees alone grow with operation count at fixed fee (more payments, same volume, shrinks floats, so only the fee component is compared)
    assert comp(compute_costs(plan(p=6, n=2), cp()), "transaction_fees").amount_stroops > comp(compute_costs(plan(p=3, n=2), cp()), "transaction_fees").amount_stroops
    assert compute_costs(pl, cp(external_service_stroops=1)).total_stroops == base + 1


def test_zero_payment_plan_costs_nothing_but_still_needs_fee_input_disclosure():
    b = compute_costs(plan(p=0, n=0, v=0), cp())
    assert b.total_stroops == 0 and comp(b, "capital_opportunity_cost").amount_stroops == 0
