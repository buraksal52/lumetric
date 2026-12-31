"""Contract (SAC) transfers seen in the target's feed (DATA-05 wiring).

Decision recorded in BACKLOG.md (DATA-05): SAC transfers are shown as their own observation and are NOT counted as
payments. They do not enter the payment count, unique payers, volume, the scenario inputs, the estimate or the coverage
definition of 'complete'. Only transfers of the requested asset, inside the period, in successful transactions, that
involve the target as sender or recipient and that appear in the target's Horizon payments feed are listed. Custom
token contracts, other contract events and x402 are not interpreted, and no claim is made about generic
contract-address support.
"""
from __future__ import annotations

from typing import Any

from app.core.collector import CollectionResult
from app.schemas.analysis import Coverage

CONTRACT_TRANSFERS_VERSION = "1.0"
SCOPE = ("Stellar Asset Contract (SAC) 'transfer' balance changes of the requested asset, in successful transactions inside the "
         "period, that involve the target and appear in the target's Horizon payments feed. They are shown next to the payments "
         "and are not counted in them.")
LIMITS = ["Not counted in the payment count, payers, volume or the estimate: whether such transfers should count as payments is a separate decision.",
          "Custom token contracts, other contract events and operations without balance changes are not interpreted (counted below as 'not interpreted').",
          "Transfers that do not appear in the target's payments feed are not seen."]


def build_contract_transfers(col: CollectionResult, target: str, coverage: Coverage) -> dict[str, Any]:
    complete = coverage is Coverage.COMPLETE
    ts = col.contract_transfers
    to_t = [t for t in ts if t.recipient == target]
    from_t = [t for t in ts if t.sender == target and t.recipient != target]
    return {
        "version": CONTRACT_TRANSFERS_VERSION, "scope": SCOPE, "limits": LIMITS, "counted_as_payments": False,
        "status": "complete" if complete else "partial",
        "reason": None if complete else "collection coverage is " + coverage.value + "; contract transfers may be missing",
        "transfers_to_target": len(to_t), "transfers_from_target": len(from_t),
        "to_target_total_stroops": sum(t.amount_stroops for t in to_t), "from_target_total_stroops": sum(t.amount_stroops for t in from_t),
        "not_interpreted_operations": col.contract_unsupported,
        "transfers": [{"transfer_id": t.transfer_id, "operation_id": t.operation_id, "transaction_hash": t.transaction_hash,
                       "created_at": t.created_at.isoformat(), "sender": t.sender, "recipient": t.recipient,
                       "amount_stroops": t.amount_stroops, "source_url": t.source_url} for t in ts],
    }
