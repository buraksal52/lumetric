"""Coverage and missing-data report (COV-01). Observed collection facts only; no scenario assumptions.

``complete`` here means: under the collection rules the walk reached the start of the requested period (or the end of
the account's payment feed) without a source error or page cap. It does not mean every kind of activity was seen:
only classic ``payment`` operations to the target are collected.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from app.core.relationships import RelationshipReport, Status
from app.schemas.analysis import DataQuality

COMPLETE_MEANS = ("Complete = the walk reached the start of the requested period (or the end of the feed) with no source error "
                  "and no page cap, and the requested period had ended at collection time. Only classic payment operations are collected, to the target and from the target (reported separately under outgoing); other activity is not covered.")


def _ledger(rel: RelationshipReport | None) -> dict[str, Any]:
    if rel is None or rel.ledger_transactions == 0:
        return {"status": "unavailable", "min": None, "max": None, "transactions_with_ledger": 0,
                "note": "Payment records carry no ledger number; no transaction lookup reported one."}
    full = rel.transactions_not_looked_up == 0 and not rel.transactions_fee_unknown
    return {"status": "from_looked_up_transactions" if full else "partial_from_looked_up_transactions",
            "min": rel.ledger_min, "max": rel.ledger_max, "transactions_with_ledger": rel.ledger_transactions,
            "transactions_total": rel.transactions_total,
            "note": ("Range of the ledgers of all counted transactions." if full else
                     "Range covers only the transactions that were looked up; others are unknown, so the range may be wider.")}


def build_coverage_report(quality: DataQuality, rel: RelationshipReport | None, source: dict[str, Any] | None,
                          outgoing: dict[str, Any] | None = None) -> dict[str, Any]:
    d = quality.detail
    funders = list(rel.funders) if rel else []
    known_f = sum(1 for f in funders if f.status is Status.OBSERVED)
    return {
        "status": quality.coverage.value,
        "reasons": list(quality.partial_reasons),
        "complete_means": COMPLETE_MEANS,
        "period_ended_at_collection": None if (d is None or not (source or {}).get("collected_at")) else d.requested_end <= datetime.fromisoformat(source["collected_at"]),
        "source": {"name": quality.source, **(source or {})},
        "requested_period": None if d is None else {"start": d.requested_start.isoformat(), "end_exclusive": d.requested_end.isoformat()},
        "examined_window": None if d is None else {
            "newest_record_at": d.newest_record_at.isoformat() if d.newest_record_at else None,
            "oldest_record_at": d.oldest_record_at.isoformat() if d.oldest_record_at else None,
            "stop_reason": d.stop_reason,
            "note": "Records of any type seen in the feed; the feed is walked newest-first and stops at the period start."},
        "pagination": {"pages_fetched": quality.pages_fetched, "records_seen": quality.records_seen,
                       "page_limit": None if d is None else d.page_limit, "max_pages": None if d is None else d.max_pages},
        "limits": {"relationships": dict(rel.limits) if rel else {}},
        "errors": [] if d is None else list(d.errors),
        "ledger_range": _ledger(rel),
        "funders": None if rel is None else {"looked_up": len(funders), "observed": known_f, "unknown": len(funders) - known_f,
                                             "not_looked_up": rel.funder_lookups_skipped},
        "fee_payers": None if rel is None else {"transactions_total": rel.transactions_total,
                                                "fee_known": rel.transactions_total - len(rel.transactions_fee_unknown) - rel.transactions_not_looked_up,
                                                "fee_unknown": len(rel.transactions_fee_unknown),
                                                "not_looked_up": rel.transactions_not_looked_up},
        "outgoing": {"status": "not_collected", "note": "This analysis was made before payments sent by the target were collected; they are unknown, not zero."}
                    if outgoing is None else {"status": outgoing["status"], "payments_counted": outgoing["payments_counted"],
                                              "excluded": outgoing["excluded"], "scope": outgoing["scope"], "reason": outgoing["reason"]},
        "unknown_fields": list(quality.unknown_fields),
        "unsupported": list(quality.unsupported),
    }
