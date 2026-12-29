"""Payments sent by the target (DATA-10, design in docs/DESIGN_OUTGOING_PAYMENTS.md).

Observed facts only: classic ``payment`` operations from the target to another account, in the requested asset and
period, taken from the same feed walk as the incoming payments. Money that left by other means (path payments, claimable
balances, account merges, contract transfers) is not in these figures. A returned share is a description of money
movement, not a verdict and not a statement about intent.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.core.collector import CollectionResult
from app.schemas.analysis import Coverage

OUTGOING_VERSION = "1.0"
SHARE_PLACES = Decimal("0.0001")   # the returned share is rounded half-up to 4 decimal places (0.0001 = 0.01 percentage point)
SCOPE = ("Classic payment operations sent by the target in the requested asset and period. Path payments, claimable balances, account "
         "merges, contract transfers and payments returned after the period are not counted.")
LIMITS = [
    "Money moving back to the addresses that paid has many ordinary explanations (refunds, cashback, exchange flows); the share is a description, not a conclusion about any account.",
    "Only classic payments of the requested asset within the period are counted; other ways money can leave the target are not covered.",
]


def build_outgoing(col: CollectionResult, target: str, incoming_volume: int, coverage: Coverage) -> dict[str, Any]:
    complete = coverage is Coverage.COMPLETE
    payers = {p.payer for p in col.payments if p.payer != target}
    ops = col.outgoing
    returned = sum(o.amount_stroops for o in ops if o.recipient in payers)
    total = sum(o.amount_stroops for o in ops)
    out: dict[str, Any] = {
        "version": OUTGOING_VERSION, "scope": SCOPE, "limits": LIMITS,
        "status": "complete" if complete else "partial",
        "reason": None if complete else "collection coverage is " + coverage.value + "; payments sent by the target may be missing, so no total or share is stated",
        "payments_counted": len(ops), "excluded": dict(col.outgoing_excluded),
        "operations": [{"operation_id": o.operation_id, "transaction_hash": o.transaction_hash, "created_at": o.created_at.isoformat(),
                        "recipient": o.recipient, "amount_stroops": o.amount_stroops, "source_url": o.source_url} for o in ops],
        "incoming_volume_stroops": incoming_volume,
        "outgoing_total_stroops": None, "returned_to_payers_stroops": None, "other_outgoing_stroops": None,
        "payers_with_return": None, "returned_share": None, "net_remaining_stroops": None, "net_note": None,
    }
    if not complete:
        return out
    out.update(outgoing_total_stroops=total, returned_to_payers_stroops=returned, other_outgoing_stroops=total - returned,
               payers_with_return=len({o.recipient for o in ops if o.recipient in payers}))
    if incoming_volume > 0:
        out["returned_share"] = str((Decimal(returned) / Decimal(incoming_volume)).quantize(SHARE_PLACES, rounding=ROUND_HALF_UP))
        out["net_remaining_stroops"] = incoming_volume - returned
        out["net_note"] = ("Counted incoming volume minus what was sent back to the paying addresses in the same period; "
                           "negative when more was returned than received in the period (for example earlier receipts).")
    return out
