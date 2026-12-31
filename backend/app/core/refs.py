"""Source references for findings and signals (HACK-02).

A reference list is attached to a finding only when the stored data can say exactly which records the rule used:

- ``direct``: the listed records are the ones the statement is about (for example the payments of the largest payer address).
- ``all_inputs``: the statement is computed from every counted payment and no subset is singled out; nothing is listed
  per item, the count says how many payments went in.
- ``none``: the statement rests on data for which no per-record list is stored (for example which transactions a fee payer
  paid for), or the statement could not be made. The note says why.

Items carry the Horizon URL that was recorded at collection time; nothing here is fetched or guessed. At most ``MAX_ITEMS``
items are listed; ``total`` is the full count so a cut list is never mistaken for a complete one.
"""
from __future__ import annotations

from typing import Any, Iterable

MAX_ITEMS = 25
EMPTY = "No stored record matched this rule, so there is nothing to link."


def _item(kind: str, ident: str, url: str | None, tx: str | None = None) -> dict[str, Any]:
    return {"kind": kind, "id": ident, "url": url, "transaction_hash": tx}


def direct_operations(ops: Iterable[dict[str, Any]], what: str) -> dict[str, Any]:
    ops = list(ops)
    return {"basis": "direct", "what": what, "total": len(ops), "shown": min(len(ops), MAX_ITEMS), "note": None if ops else EMPTY,
            "items": [_item("operation", o["operation_id"], o.get("source_url"), o.get("transaction_hash")) for o in ops[:MAX_ITEMS]]}


def direct_creations(entries: Iterable[dict[str, Any]], what: str) -> dict[str, Any]:
    entries = list(entries)
    return {"basis": "direct", "what": what, "total": len(entries), "shown": min(len(entries), MAX_ITEMS), "note": None if entries else EMPTY,
            "items": [_item("creation_record", e["account"], e.get("source_url")) for e in entries[:MAX_ITEMS]]}


def all_inputs(count: int, what: str) -> dict[str, Any]:
    return {"basis": "all_inputs", "what": what, "total": count, "shown": 0, "items": [],
            "note": f"Computed from all {count} counted {'payment' if count == 1 else 'payments'}; no subset of them is singled out, so none is listed here. The full list is in the evidence file."}


def none(note: str) -> dict[str, Any]:
    return {"basis": "none", "what": None, "total": 0, "shown": 0, "items": [], "note": note}
