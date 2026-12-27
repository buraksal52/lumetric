"""Stellar Asset Contract (SAC) transfer adapter (DATA-05).

Supported scope, verified in DISC-03 on Testnet: Horizon ``invoke_host_function`` operations whose
``asset_balance_changes`` list contains entries of ``type == "transfer"`` (value moved by a SAC for a classic asset).
Each such entry becomes one ``SacTransfer``. Nothing else is interpreted: custom token contracts, arbitrary contract
events, ``mint``/``burn``/``clawback`` changes, operations without ``asset_balance_changes`` and every other operation type
are reported in ``unsupported`` with a reason. No claim is made about generic contract-address support or x402.
``from``/``to`` may be a ``G...`` account or a ``C...`` contract address, so this is a separate model from
``PaymentOperation`` and is NOT counted in payment metrics by default (that would be a metric decision, not taken here).
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import Asset, AssetType, parse_amount_stroops


class SacTransfer(BaseModel):
    model_config = ConfigDict(frozen=True)

    transfer_id: str = Field(description="'<operation_id>#<index in asset_balance_changes>'")
    operation_id: str
    transaction_hash: str
    transaction_successful: bool
    created_at: datetime
    sender: str
    recipient: str
    asset: Asset
    amount_stroops: int = Field(ge=0)
    source_url: str | None = None


class SacParseResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    transfers: tuple[SacTransfer, ...] = ()
    unsupported: tuple[str, ...] = ()


def _asset(entry: dict) -> Asset:
    at = entry["asset_type"]
    if at == "native":
        return Asset.native()
    return Asset(type=AssetType(at), code=entry.get("asset_code"), issuer=entry.get("asset_issuer"))


def sac_transfers_from_operation(rec: dict) -> SacParseResult:
    """Extract SAC transfers from one Horizon operation record. Never raises for unsupported shapes."""
    if rec.get("type") != "invoke_host_function":
        return SacParseResult(unsupported=(f"operation type {rec.get('type')!r} is not supported",))
    changes = rec.get("asset_balance_changes")
    if not changes:
        return SacParseResult(unsupported=("invoke_host_function without asset_balance_changes: contract effects are not interpreted",))
    transfers: list[SacTransfer] = []
    unsupported: list[str] = []
    for i, ch in enumerate(changes):
        kind = ch.get("type")
        if kind != "transfer":
            unsupported.append(f"asset_balance_changes[{i}] type {kind!r} is not supported")
            continue
        try:
            transfers.append(SacTransfer(
                transfer_id=f"{rec['id']}#{i}", operation_id=rec["id"], transaction_hash=rec["transaction_hash"],
                transaction_successful=rec["transaction_successful"],
                created_at=datetime.fromisoformat(rec["created_at"].replace("Z", "+00:00")),
                sender=ch["from"], recipient=ch["to"], asset=_asset(ch), amount_stroops=parse_amount_stroops(ch["amount"]),
                source_url=rec.get("_links", {}).get("self", {}).get("href")))
        except (KeyError, ValueError) as e:
            unsupported.append(f"asset_balance_changes[{i}] could not be read: {e}")
    return SacParseResult(transfers=tuple(transfers), unsupported=tuple(unsupported))
