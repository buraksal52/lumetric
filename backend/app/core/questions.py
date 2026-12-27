"""Observation-based follow-up question templates (REPORT-02).

Each question states the observation it rests on and is generated only when that observation is known and
non-trivial. Unknown or unsupported data never produce a question about the missing fact (except a data-completeness
request). Wording is neutral: no accusation, no claim about intent, identity or fraud.
"""
from __future__ import annotations

from typing import Any


def _pct(part: int, whole: int) -> str:
    return f"{part * 100 // whole}%" if whole else "0%"


def generate_questions(result: dict[str, Any] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not result:
        return out

    q = result.get("data_quality")
    if q and q.get("coverage") != "complete":
        out.append({"id": "data_completeness", "kind": "data",
                    "observation": f"Data coverage was {q['coverage']}: {'; '.join(q.get('partial_reasons', [])) or 'no reason recorded'}.",
                    "question": "Can you provide a complete export of payments to this address for the period, or confirm the figures independently?",
                    "evidence": ["data_quality.coverage", "data_quality.partial_reasons"]})

    act = (result.get("observations") or {}).get("activity")
    if not act or act["payment_count"] == 0:
        return out
    rel = result.get("relationships") or {}
    edges = rel.get("edges") or []

    n, p = act["distinct_payers"], act["payment_count"]
    text = f"{p} payments came from {n} distinct payer address(es)."
    ev = ["observations.activity.payment_count", "observations.activity.distinct_payers"]
    if edges and not rel.get("edges_truncated"):
        top = max(edges, key=lambda e: e["volume_stroops"])
        text += f" The largest payer address accounts for {_pct(top['volume_stroops'], act['volume_stroops'])} of the volume."
        ev.append("relationships.edges")
    out.append({"id": "payer_independence", "kind": "payers", "observation": text, "evidence": ev,
                "question": "How do customers of this address typically pay, and can you describe which payer addresses belong to independent customers? (An address is not necessarily a person.)"})

    if act.get("self_payments", 0) > 0:
        out.append({"id": "self_payments", "kind": "payers",
                    "observation": f"{act['self_payments']} payment(s) were sent from the target address itself.",
                    "question": "What are the payments sent from the target address to itself used for?",
                    "evidence": ["observations.activity.self_payments"]})

    funders = rel.get("funders") or []
    known = [f for f in funders if f["status"] == "observed"]
    groups = rel.get("funder_groups") or {}
    if groups and max(groups.values()) >= 2:
        k = max(groups.values())
        out.append({"id": "shared_funder", "kind": "relationships",
                    "observation": f"{k} of {len(known)} payer address(es) with an observed funder were created by the same account.",
                    "question": "Is there a business reason for these accounts sharing a creator (for example a wallet provider or onboarding service)? A shared creator does not by itself show common control.",
                    "evidence": ["relationships.funder_groups", "relationships.funders"]})
    unknown_f = [f for f in funders if f["status"] != "observed"]
    if unknown_f:
        out.append({"id": "unknown_funders", "kind": "data",
                    "observation": f"The funder could not be established for {len(unknown_f)} payer address(es).",
                    "question": "Can you provide account-creation or funding records for these payer addresses?",
                    "evidence": ["relationships.funders"]})

    fee = rel.get("fee_payers") or []
    looked = sum(f["transaction_count"] for f in fee)
    if len(fee) == 1 and looked >= 2 and n >= 2:
        out.append({"id": "single_fee_payer", "kind": "relationships",
                    "observation": f"One fee-paying account covered all {looked} looked-up transactions from {n} payer addresses.",
                    "question": "Is a sponsoring service or wallet provider paying fees for these customers? Paying fees for another account is a normal Stellar feature and says nothing about intent.",
                    "evidence": ["relationships.fee_payers"]})
    return out
