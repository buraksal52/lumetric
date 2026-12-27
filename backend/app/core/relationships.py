"""Observed relationships and flow data (DATA-04).

Observed edges come only from collected in-scope payments (payer -> target). No edge is ever emitted for
an unobserved return or any other inferred transfer. Funder and fee-payer facts are looked up from Horizon;
anything that could not be established is reported as ``unknown`` with a reason, kept apart from observations.
A shared funder or fee payer does not mean one person; a different fee payer is not suspicious in itself.
"""
from __future__ import annotations

from collections import defaultdict
from enum import Enum
from typing import Callable, Iterable

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import Asset, PaymentOperation
from app.stellar.horizon_client import HorizonError

FetchJson = Callable[[str], dict]
DEFAULT_MAX_EDGES = 100
DEFAULT_MAX_REFS = 50
DEFAULT_MAX_LOOKUPS = 50
DEFAULT_MAX_TX_LOOKUPS = 200


class Status(str, Enum):
    OBSERVED = "observed"
    UNKNOWN = "unknown"


class FlowEdge(BaseModel):
    """Aggregated observed transfers from one payer address to the target."""
    model_config = ConfigDict(frozen=True)

    kind: str = "observed"
    source: str
    target: str
    asset: Asset
    payment_count: int
    volume_stroops: int
    operation_ids: tuple[str, ...] = Field(description="up to max_refs operation ids, oldest first")
    source_urls: tuple[str, ...]
    refs_truncated: bool


class FunderRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    account: str
    status: Status
    funder: str | None = None
    source_url: str | None = None
    reason: str | None = Field(default=None, description="why unknown, or caveat when observed")


class FeePayerRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    fee_account: str
    transaction_count: int
    fee_charged_stroops: int = Field(description="sum of fee_charged, each transaction counted once")
    fee_bump_transactions: int


class RelationshipReport(BaseModel):
    edges: tuple[FlowEdge, ...]
    edges_total: int
    edges_truncated: bool
    funders: tuple[FunderRecord, ...]
    funder_lookups_skipped: int
    funder_groups: dict[str, int] = Field(description="observed funder -> number of payers; not an identity claim")
    fee_payers: tuple[FeePayerRecord, ...]
    transactions_total: int
    transactions_fee_unknown: tuple[str, ...]
    transactions_not_looked_up: int = Field(default=0, description="transactions beyond the lookup limit; their fees are unknown")
    ledger_min: int | None = Field(default=None, description="lowest ledger among looked-up transactions")
    ledger_max: int | None = Field(default=None, description="highest ledger among looked-up transactions")
    ledger_transactions: int = Field(default=0, description="looked-up transactions that reported a ledger")
    limits: dict[str, int] = Field(default_factory=dict, description="lookup limits applied")
    notes: tuple[str, ...]


def _flow_edges(payments: list[PaymentOperation], target: str, max_edges: int, max_refs: int):
    by_payer: dict[str, list[PaymentOperation]] = defaultdict(list)
    for p in payments:
        by_payer[p.payer].append(p)
    edges = []
    for payer, ps in by_payer.items():
        ps = sorted(ps, key=lambda o: (o.created_at, o.operation_id))
        shown = ps[:max_refs]
        edges.append(FlowEdge(
            source=payer, target=target, asset=ps[0].asset, payment_count=len(ps),
            volume_stroops=sum(o.amount_stroops for o in ps),
            operation_ids=tuple(o.operation_id for o in shown),
            source_urls=tuple(o.source_url for o in shown if o.source_url), refs_truncated=len(ps) > len(shown)))
    edges.sort(key=lambda e: (-e.volume_stroops, e.source))
    return tuple(edges[:max_edges]), len(edges)


def _lookup_funder(account: str, base_url: str, fetch: FetchJson) -> FunderRecord:
    url = f"{base_url}/accounts/{account}/operations?order=asc&limit=1"
    try:
        recs = fetch(url).get("_embedded", {}).get("records", [])
    except HorizonError as e:
        return FunderRecord(account=account, status=Status.UNKNOWN, reason=f"lookup failed: {e}")
    if not recs:
        return FunderRecord(account=account, status=Status.UNKNOWN, reason="no operations found for account")
    op = recs[0]
    ref = op.get("_links", {}).get("self", {}).get("href")
    if op.get("type") == "create_account" and op.get("account") == account and op.get("funder"):
        return FunderRecord(account=account, status=Status.OBSERVED, funder=op["funder"], source_url=ref,
                            reason="funder = source of create_account; with sponsorship the reserve payer may differ")
    return FunderRecord(account=account, status=Status.UNKNOWN, source_url=ref,
                        reason=f"first operation is {op.get('type')!r}, not create_account; funder not established")


def _fee_payers(tx_hashes: Iterable[str], base_url: str, fetch: FetchJson):
    agg: dict[str, list[int]] = {}
    unknown: list[str] = []
    ledgers: list[int] = []
    for h in sorted(set(tx_hashes)):  # each transaction once, however many payment ops it holds
        try:
            tx = fetch(f"{base_url}/transactions/{h}")
            fee_account, fee = tx["fee_account"], int(tx["fee_charged"])
        except (HorizonError, KeyError, ValueError):
            unknown.append(h)
            continue
        if isinstance(tx.get("ledger"), int):
            ledgers.append(tx["ledger"])
        a = agg.setdefault(fee_account, [0, 0, 0])
        a[0] += 1
        a[1] += fee
        a[2] += 1 if tx.get("fee_bump_transaction") else 0
    recs = tuple(FeePayerRecord(fee_account=k, transaction_count=v[0], fee_charged_stroops=v[1], fee_bump_transactions=v[2])
                 for k, v in sorted(agg.items()))
    return recs, tuple(unknown), ledgers


def build_relationships(payments: list[PaymentOperation], target: str, fetch: FetchJson, base_url: str,
                        max_edges: int = DEFAULT_MAX_EDGES, max_refs: int = DEFAULT_MAX_REFS,
                        max_lookups: int = DEFAULT_MAX_LOOKUPS,
                        max_tx_lookups: int = DEFAULT_MAX_TX_LOOKUPS) -> RelationshipReport:
    base_url = base_url.rstrip("/")
    edges, total = _flow_edges(payments, target, max_edges, max_refs)

    payers = sorted({p.payer for p in payments}, key=lambda a: (-sum(p.amount_stroops for p in payments if p.payer == a), a))
    to_look = payers[:max_lookups]
    funders = [_lookup_funder(a, base_url, fetch) for a in to_look]
    skipped = len(payers) - len(to_look)
    groups: dict[str, int] = defaultdict(int)
    for f in funders:
        if f.status is Status.OBSERVED:
            groups[f.funder] += 1

    txs = {p.transaction_hash for p in payments}
    ordered_txs = sorted(txs)
    fee_payers, fee_unknown, ledgers = _fee_payers(ordered_txs[:max_tx_lookups], base_url, fetch)
    tx_skipped = max(0, len(ordered_txs) - max_tx_lookups)

    notes = ["Edges are observed payer->target payments only; no return or onward transfer is inferred.",
             "A shared funder or fee payer does not show common control; separate ones do not show different people."]
    if total > len(edges):
        notes.append(f"Edge list truncated to {len(edges)} of {total} payers (largest volume first).")
    if skipped:
        notes.append(f"Funder lookup skipped for {skipped} payer(s) beyond the limit of {max_lookups}; their funder is unknown.")
    if tx_skipped:
        notes.append(f"Fee lookup skipped for {tx_skipped} transaction(s) beyond the limit of {max_tx_lookups}; fee totals are incomplete.")
    return RelationshipReport(edges=edges, edges_total=total, edges_truncated=total > len(edges), funders=tuple(funders),
                              funder_lookups_skipped=skipped, funder_groups=dict(groups), fee_payers=fee_payers,
                              transactions_total=len(txs), transactions_fee_unknown=fee_unknown, transactions_not_looked_up=tx_skipped, notes=tuple(notes),
                              ledger_min=min(ledgers) if ledgers else None, ledger_max=max(ledgers) if ledgers else None,
                              ledger_transactions=len(ledgers),
                              limits={"max_edges": max_edges, "max_funder_lookups": max_lookups, "max_transaction_lookups": max_tx_lookups})
