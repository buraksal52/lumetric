"""Observed activity metrics and daily timeline (DATA-03).

All values are observations over the collected payments. ``distinct_payers`` counts payer *addresses*,
not people. Period-wide distinct payers are computed from the set of addresses over the whole period,
never as the sum of daily distinct counts. Amounts are integer stroops. Days are UTC calendar days.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Iterable

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import Asset, PaymentOperation, Period


class DailyMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)

    day: date
    payment_count: int = Field(ge=0)
    volume_stroops: int = Field(ge=0)
    distinct_payers: int = Field(ge=0, description="distinct payer addresses on this day only; not summable")


class ActivityMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)

    asset: Asset
    payment_count: int
    volume_stroops: int
    distinct_payers: int = Field(description="distinct payer addresses over the whole period")
    self_payments: int = Field(description="payments whose payer is the target itself (included in the counts)")
    daily: tuple[DailyMetrics, ...]


def _days(period: Period) -> list[date]:
    first = period.start.date()
    last = (period.end - timedelta(microseconds=1)).date()  # end is exclusive
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def compute_activity(payments: Iterable[PaymentOperation], period: Period, asset: Asset, target: str) -> ActivityMetrics:
    """Raises ValueError for a payment outside the period or in another asset (never silently mixed)."""
    by_day: dict[date, list[PaymentOperation]] = {d: [] for d in _days(period)}
    seen: set[str] = set()
    for p in payments:
        if p.asset != asset:
            raise ValueError(f"payment {p.operation_id} has asset {p.asset.key}, expected {asset.key}")
        if not period.contains(p.created_at):
            raise ValueError(f"payment {p.operation_id} at {p.created_at.isoformat()} is outside the period")
        if p.operation_id in seen:
            raise ValueError(f"duplicate operation id {p.operation_id}")
        seen.add(p.operation_id)
        by_day[p.created_at.date()].append(p)

    daily = tuple(
        DailyMetrics(day=d, payment_count=len(ps), volume_stroops=sum(p.amount_stroops for p in ps),
                     distinct_payers=len({p.payer for p in ps}))
        for d, ps in sorted(by_day.items()))
    allp = [p for ps in by_day.values() for p in ps]
    return ActivityMetrics(
        asset=asset, payment_count=len(allp), volume_stroops=sum(p.amount_stroops for p in allp),
        distinct_payers=len({p.payer for p in allp}), self_payments=sum(p.payer == target for p in allp), daily=daily)
