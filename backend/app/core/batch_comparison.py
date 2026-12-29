"""Batch comparison of several stored analyses (REPORT-08).

Ranks analyses by reward-to-estimate ratio (stated reward / estimated cost of the plan, both XLM stroops, from each
analysis's stored decision card). Only analyses that are comparable are ranked together: they must share network,
asset, period length, scenario and version, scenario and cost parameters, and the decision-card version and policy.
Every analysis that differs on one of these goes to a separate group; an analysis with no usable decision card, an
incomplete result or a zero estimate is listed as not ranked, with the reason. A rank is descriptive: a larger ratio
means a larger stated reward relative to the modeled cost of one plan under stated assumptions. It is decision
support, not a fraud verdict and not a statement about any account. Exact Decimal arithmetic; no floats.
"""
from __future__ import annotations

import json
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.core.comparison import _params
from app.core.normalization import build_normalization
from app.schemas.api import AnalysisRecord, AnalysisStatus

BATCH_VERSION = "1.1"
MIN_ITEMS, MAX_ITEMS = 2, 20
LIMITS = [
    "The ranking is decision support, not a fraud verdict and not a statement about any account.",
    "Each estimate is the modeled cost of one defined plan under stated assumptions; it is not a proven minimum.",
    "Only analyses with the same network, asset, period length, scenario version, parameters and policy are ranked together.",
    "The reward is the amount stated for each analysis; a larger ratio reflects the stated reward, not the target's behavior.",
]


def _asset(rec: AnalysisRecord) -> str:
    a = rec.request["asset"]
    return "native" if a["type"] == "native" else f"{a['code']}:{a['issuer']}"


def _unusable(rec: AnalysisRecord) -> str | None:
    res = rec.result or {}
    card = res.get("decision")
    if rec.status is not AnalysisStatus.COMPLETE:
        return f"The analysis is {rec.status.value}, not complete."
    if not card:
        return "No decision card is stored for this analysis; state a reward first."
    if card.get("band") == "cannot_decide":
        return "The decision card cannot decide: " + (card.get("reasons") or ["inputs are incomplete"])[0]
    est, reward = card.get("estimate_stroops"), card.get("reward_xlm_stroops")
    if not isinstance(est, int) or not isinstance(reward, int) or est <= 0 or reward <= 0:
        return "The estimate or the reward is zero or missing, so a ratio is not defined."
    if (res.get("scenario") or {}).get("status") != "complete":
        return "The scenario result is not complete."
    return None


def _key(rec: AnalysisRecord) -> dict[str, Any]:
    sc = (rec.result or {})["scenario"]
    start, end = datetime.fromisoformat(rec.request["start"]), datetime.fromisoformat(rec.request["end"])
    card = rec.result["decision"]
    return {
        "network": rec.request["network"], "asset": _asset(rec), "period_length": str(end - start),
        "scenario": f"{sc['scenario']} {sc['scenario_version']}", "parameters": dict(sorted(_params(rec).items())),
        "decision_version": card.get("version"), "policy": {k: card["policy"][k] for k in ("acceptable_ratio", "caution_ratio")},
    }


def _entry(rec: AnalysisRecord) -> dict[str, Any]:
    card = (rec.result or {})["decision"]
    est, reward = card["estimate_stroops"], card["reward_xlm_stroops"]
    ratio = Decimal(reward) / Decimal(est)
    return {"analysis_id": rec.id, "target": rec.request["target"], "label": rec.request.get("label"),
            "start": rec.request["start"], "end": rec.request["end"], "estimate_stroops": est, "reward_xlm_stroops": reward,
            "reward_to_estimate": format(ratio.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP), "f"),
            "decision_band": card["band"], "_ratio": ratio,
            **{i["id"]: i["value"] for i in build_normalization(rec.result)["items"]}}


def build_batch_comparison(records: list[AnalysisRecord]) -> dict[str, Any]:
    if not (MIN_ITEMS <= len(records) <= MAX_ITEMS):
        raise ValueError(f"a batch needs {MIN_ITEMS} to {MAX_ITEMS} analyses")
    if len({r.id for r in records}) != len(records):
        raise ValueError("the same analysis appears more than once")
    groups: dict[str, dict[str, Any]] = {}
    not_ranked: list[dict[str, Any]] = []
    for rec in records:
        why = _unusable(rec)
        if why:
            not_ranked.append({"analysis_id": rec.id, "target": rec.request["target"], "reason": why})
            continue
        key = _key(rec)
        g = groups.setdefault(json.dumps(key, sort_keys=True), {"basis": key, "items": []})
        g["items"].append(_entry(rec))
    out_groups: list[dict[str, Any]] = []
    for g in groups.values():
        items = sorted(g["items"], key=lambda e: (-e["_ratio"], e["analysis_id"]))
        if len(items) < 2:
            e = items[0]
            not_ranked.append({"analysis_id": e["analysis_id"], "target": e["target"],
                               "reason": "No other analysis in the batch has the same network, asset, period length, scenario, "
                                         "parameters and policy, so there is nothing to rank it against."})
            continue
        rank, prev = 0, None
        for i, e in enumerate(items, start=1):
            if e["_ratio"] != prev:
                rank, prev = i, e["_ratio"]
            e["rank"] = rank
        out_groups.append({"basis": g["basis"], "ranking": [{k: v for k, v in e.items() if k != "_ratio"} for e in items]})
    out_groups.sort(key=lambda g: g["ranking"][0]["analysis_id"])
    return {"version": BATCH_VERSION, "ranked_by": "reward_to_estimate (stated reward / estimated plan cost, descending; equal ratios share a rank)",
            "groups": out_groups, "not_ranked": not_ranked,
            "note": ("Groups are never merged: analyses that differ in network, asset, period length, scenario, parameters or policy "
                     "are not ranked against each other."), "limits": LIMITS}
