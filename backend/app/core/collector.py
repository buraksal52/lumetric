"""Collect supported classic payments to a target (DATA-02).

Scope of a counted record: operation type ``payment``, ``to`` == target, successful transaction,
asset equals the requested asset, ``created_at`` inside UTC [start, end). Everything else is excluded
and counted in ``CollectionResult.excluded``. Out-of-scope types are listed as unsupported, not hidden.

Horizon ignores start_time/end_time on this endpoint (docs/DISCOVERY.md), so the period is applied
client-side while walking pages newest-first and stopping once records are older than ``start``.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from app.schemas.analysis import (AnalysisRequest, Coverage, DataQuality, PaymentOperation)
from app.stellar.horizon_client import HorizonError

FetchJson = Callable[[str], dict]

DEFAULT_MAX_PAGES = 50


@dataclass
class CollectionResult:
    payments: list[PaymentOperation]
    quality: DataQuality
    excluded: dict[str, int] = field(default_factory=dict)
    duplicates_dropped: int = 0


def _parse_time(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def collect_payments(request: AnalysisRequest, first_url: str, fetch: FetchJson,
                     max_pages: int = DEFAULT_MAX_PAGES, source: str = "horizon") -> CollectionResult:
    period = request.period
    payments: dict[str, PaymentOperation] = {}
    excluded: Counter[str] = Counter()
    unsupported: Counter[str] = Counter()
    dupes = pages = seen = 0
    reasons: list[str] = []
    reached_start = exhausted = False
    url: str | None = first_url

    while url:
        if pages >= max_pages:
            reasons.append(f"page cap of {max_pages} reached before period start was covered")
            break
        try:
            page = fetch(url)
        except HorizonError as e:
            reasons.append(f"source error after {pages} page(s): {e}")
            break
        pages += 1
        records = page.get("_embedded", {}).get("records", [])
        if not records:
            exhausted = True
            break
        for rec in records:
            seen += 1
            created = _parse_time(rec["created_at"])
            if created < period.start:
                reached_start = True  # newest-first: all further records are older
                excluded["before_period"] += 1
                continue
            if rec.get("type") != "payment":
                unsupported[rec.get("type", "unknown")] += 1
                continue
            if not period.contains(created):
                excluded["after_period"] += 1
                continue
            if not rec.get("transaction_successful", False):
                excluded["failed_transaction"] += 1
                continue
            if rec.get("to") != request.target:
                excluded["not_to_target"] += 1
                continue
            try:
                op = PaymentOperation.from_horizon(rec)
            except (ValueError, KeyError) as e:
                excluded["invalid_record"] += 1
                reasons.append(f"invalid record {rec.get('id')}: {e}")
                continue
            if op.asset != request.asset:
                excluded["other_asset"] += 1
                continue
            if op.operation_id in payments:
                dupes += 1
                continue
            payments[op.operation_id] = op
        if reached_start:
            break
        url = page.get("_links", {}).get("next", {}).get("href")
        if url is None:
            exhausted = True

    complete = (reached_start or exhausted) and not reasons
    if not complete and not reasons:
        reasons.append("collection stopped before covering the period")
    if pages == 0 and reasons:
        coverage = Coverage.FAILED
    else:
        coverage = Coverage.COMPLETE if complete else Coverage.PARTIAL
    quality = DataQuality(
        source=source, coverage=coverage, pages_fetched=pages, records_seen=seen,
        partial_reasons=tuple(reasons),
        unknown_fields=("fee_account", "fee_charged_stroops"),
        unsupported=tuple(f"{t}: {n} operation(s) not counted" for t, n in sorted(unsupported.items())),
    )
    ordered = sorted(payments.values(), key=lambda o: (o.created_at, o.operation_id))
    return CollectionResult(ordered, quality, dict(excluded), dupes)
