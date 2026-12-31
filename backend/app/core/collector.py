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

from app.schemas.analysis import (AnalysisRequest, Coverage, CoverageDetail, DataQuality, PaymentOperation)
from app.stellar.horizon_client import HorizonError
from app.stellar.sac_transfers import SacTransfer, sac_transfers_from_operation

FetchJson = Callable[[str], dict]

DEFAULT_MAX_PAGES = 50
PAGE_LIMIT = 200  # the `limit` used in the first URL built by the service; Horizon maximum


@dataclass
class CollectionResult:
    payments: list[PaymentOperation]
    quality: DataQuality
    excluded: dict[str, int] = field(default_factory=dict)
    duplicates_dropped: int = 0
    outgoing: list[PaymentOperation] = field(default_factory=list)   # DATA-10: payments sent BY the target (same walk)
    outgoing_excluded: dict[str, int] = field(default_factory=dict)
    contract_transfers: list[SacTransfer] = field(default_factory=list)   # DATA-05: SAC transfers seen in the feed, NOT payments
    contract_unsupported: int = 0    # invoke_host_function records in the period whose effects are not interpreted


def _parse_time(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _take_outgoing(rec: dict, request: AnalysisRequest, out: dict[str, PaymentOperation], out_excluded: Counter) -> None:
    """A successful in-period ``payment`` sent by the target to another account; kept only in the requested asset."""
    try:
        op = PaymentOperation.from_horizon(rec)
    except (ValueError, KeyError):
        out_excluded["invalid_record"] += 1
        return
    if op.asset != request.asset:
        out_excluded["other_asset"] += 1
    elif op.operation_id in out:
        out_excluded["duplicate"] += 1
    else:
        out[op.operation_id] = op


def collect_payments(request: AnalysisRequest, first_url: str, fetch: FetchJson,
                     max_pages: int = DEFAULT_MAX_PAGES, source: str = "horizon") -> CollectionResult:
    period = request.period
    payments: dict[str, PaymentOperation] = {}
    outgoing: dict[str, PaymentOperation] = {}
    sac: dict[str, SacTransfer] = {}
    sac_unsupported = 0
    out_excluded: Counter[str] = Counter()
    excluded: Counter[str] = Counter()
    unsupported: Counter[str] = Counter()
    dupes = pages = seen = 0
    reasons: list[str] = []
    errors: list[str] = []
    stop = "not_started"
    newest = oldest = None
    reached_start = exhausted = False
    url: str | None = first_url

    while url:
        if pages >= max_pages:
            reasons.append(f"page cap of {max_pages} reached before period start was covered")
            stop = "page_cap"
            break
        try:
            page = fetch(url)
        except HorizonError as e:
            reasons.append(f"source error after {pages} page(s): {e}")
            errors.append(f"source error after {pages} page(s): {e}")
            stop = "source_error"
            break
        pages += 1
        records = page.get("_embedded", {}).get("records", [])
        if not records:
            exhausted = True
            stop = "feed_exhausted"
            break
        for rec in records:
            seen += 1
            created = _parse_time(rec["created_at"])
            newest = created if newest is None or created > newest else newest
            oldest = created if oldest is None or created < oldest else oldest
            if created < period.start:
                reached_start = True  # newest-first: all further records are older
                excluded["before_period"] += 1
                continue
            if rec.get("type") != "payment":
                unsupported[rec.get("type", "unknown")] += 1
                if rec.get("type") == "invoke_host_function" and period.contains(created):
                    parsed = sac_transfers_from_operation(rec)
                    mine = [t for t in parsed.transfers if t.transaction_successful and t.asset == request.asset
                            and request.target in (t.sender, t.recipient)]
                    for t in mine:
                        sac.setdefault(t.transfer_id, t)
                    if not mine:
                        sac_unsupported += 1
                continue
            if not period.contains(created):
                excluded["after_period"] += 1
                continue
            is_out = rec.get("from") == request.target and rec.get("to") != request.target
            if not rec.get("transaction_successful", False):
                excluded["failed_transaction"] += 1
                if is_out:
                    out_excluded["failed_transaction"] += 1
                continue
            if is_out:
                _take_outgoing(rec, request, outgoing, out_excluded)
                continue
            if rec.get("to") != request.target:
                excluded["not_to_target"] += 1
                continue
            try:
                op = PaymentOperation.from_horizon(rec)
            except (ValueError, KeyError) as e:
                excluded["invalid_record"] += 1
                reasons.append(f"invalid record {rec.get('id')}: {e}")
                errors.append(f"invalid record {rec.get('id')}: {e}")
                continue
            if op.asset != request.asset:
                excluded["other_asset"] += 1
                continue
            if op.operation_id in payments:
                dupes += 1
                continue
            payments[op.operation_id] = op
        if reached_start:
            stop = "reached_period_start"
            break
        url = page.get("_links", {}).get("next", {}).get("href")
        if url is None:
            exhausted = True
            stop = "feed_exhausted"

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
        detail=CoverageDetail(requested_start=period.start, requested_end=period.end, stop_reason=stop,
                              newest_record_at=newest, oldest_record_at=oldest, page_limit=PAGE_LIMIT,
                              max_pages=max_pages, errors=tuple(errors)),
    )
    ordered = sorted(payments.values(), key=lambda o: (o.created_at, o.operation_id))
    out_ordered = sorted(outgoing.values(), key=lambda o: (o.created_at, o.operation_id))
    sac_ordered = sorted(sac.values(), key=lambda t: (t.created_at, t.transfer_id))
    return CollectionResult(ordered, quality, dict(excluded), dupes, out_ordered, dict(out_excluded), sac_ordered, sac_unsupported)
