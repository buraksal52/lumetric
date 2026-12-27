from datetime import datetime, timezone

import pytest

from app.core.activity import compute_activity
from app.schemas.analysis import Asset, PaymentOperation, Period

T = "GAIPQXYCAOKKK6LADPYJ34SIIZX3B35IJUFBZJZ2QUWVM6JQOTFC6MLE"
A = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
B = "GAYTWNZ5NKCNDCCAWU3US4JLIMRDHHEBPZEVRCHCA6HAV7BSL2MFNHQR"
UTC = timezone.utc
NATIVE = Asset.native()


def dt(d, h=0, m=0, s=0):
    return datetime(2026, 12, d, h, m, s, tzinfo=UTC)


def pay(i, when, payer, stroops, asset=NATIVE):
    return PaymentOperation(operation_id=str(i), transaction_hash="h" * 64, transaction_successful=True, created_at=when,
                            payer=payer, recipient=T, asset=asset, amount_stroops=stroops)


PERIOD = Period(start=dt(1), end=dt(4))  # days 1, 2, 3


def test_repeated_payer_period_distinct_is_not_sum_of_daily():
    ps = [pay(1, dt(1, 10), A, 10), pay(2, dt(2, 10), A, 10), pay(3, dt(3, 10), A, 10), pay(4, dt(3, 11), B, 5)]
    m = compute_activity(ps, PERIOD, NATIVE, T)
    assert [d.distinct_payers for d in m.daily] == [1, 1, 2]
    assert sum(d.distinct_payers for d in m.daily) == 4
    assert m.distinct_payers == 2                     # A and B over the whole period
    assert m.payment_count == 4 and m.volume_stroops == 35


def test_day_boundaries_are_utc_and_half_open():
    ps = [pay(1, dt(1, 23, 59, 59), A, 1), pay(2, dt(2), B, 2), pay(3, dt(3, 23, 59, 59), A, 4)]
    m = compute_activity(ps, PERIOD, NATIVE, T)
    assert [(d.day.day, d.payment_count, d.volume_stroops) for d in m.daily] == [(1, 1, 1), (2, 1, 2), (3, 1, 4)]


def test_payment_at_period_end_is_rejected_and_start_is_included():
    assert compute_activity([pay(1, dt(1), A, 1)], PERIOD, NATIVE, T).payment_count == 1
    with pytest.raises(ValueError, match="outside the period"):
        compute_activity([pay(1, dt(4), A, 1)], PERIOD, NATIVE, T)


def test_mid_day_period_days():
    p = Period(start=dt(1, 18), end=dt(3, 6))
    m = compute_activity([], p, NATIVE, T)
    assert [d.day.day for d in m.daily] == [1, 2, 3]
    p2 = Period(start=dt(1), end=dt(3))             # end at midnight: day 3 not in period
    assert [d.day.day for d in compute_activity([], p2, NATIVE, T).daily] == [1, 2]


def test_different_asset_is_never_mixed():
    usdc = Asset.issued("USDC", B)
    with pytest.raises(ValueError, match="expected native"):
        compute_activity([pay(1, dt(1), A, 1, asset=usdc)], PERIOD, NATIVE, T)
    m = compute_activity([pay(1, dt(1), A, 7, asset=usdc)], PERIOD, usdc, T)
    assert m.asset == usdc and m.volume_stroops == 7


def test_precision_one_stroop_sums_exactly():
    ps = [pay(i, dt(1, 1, 0, i % 60), A, 1) for i in range(1000)]
    m = compute_activity(ps, PERIOD, NATIVE, T)
    assert m.volume_stroops == 1000                  # 0.0001000 exactly, no float drift
    big = [pay(1, dt(1), A, 9223372036854775807), pay(2, dt(1, 1), A, 1)]
    assert compute_activity(big, PERIOD, NATIVE, T).volume_stroops == 9223372036854775808


def test_empty_period_has_zero_days_and_self_payments_are_flagged():
    m = compute_activity([], PERIOD, NATIVE, T)
    assert m.payment_count == 0 and m.distinct_payers == 0 and len(m.daily) == 3
    assert all(d.payment_count == 0 for d in m.daily)
    m = compute_activity([pay(1, dt(1), T, 1), pay(2, dt(1), A, 1)], PERIOD, NATIVE, T)
    assert m.self_payments == 1 and m.distinct_payers == 2


def test_duplicate_operation_ids_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        compute_activity([pay(1, dt(1), A, 1), pay(1, dt(1), B, 1)], PERIOD, NATIVE, T)
