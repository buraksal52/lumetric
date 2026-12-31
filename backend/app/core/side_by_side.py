"""Side-by-side view of two stored analyses of (usually) different targets (HACK-04).

This is not the period comparison (``comparison.compare_records``), which is for one address over two periods and treats
different targets as blocking. Here the targets are expected to differ; everything else that would make a difference
come from the setup instead of the targets is judged below. The rules are listed in ``RULES`` and returned with every
answer so the page can show them.

Blocking (the values are still listed, but no difference or ordering is stated):
  - a side failed or has no result;
  - different network, different asset (different units);
  - different period length: volumes, payment counts and estimates grow with the length, so v1 requires equal length
    (the start dates may differ; that is only a warning).
  Estimates are additionally not comparable when the scenario or its version differs, an estimate is missing, or the
  scenario or cost parameters differ (a cost difference could then come from the assumptions, not the targets).
Warnings (shown, nothing is hidden): different start of the period, partial or different data coverage, payments sent by
the target collected on one side only, either side carries a data label (such as synthetic or recorded data), labels
differ, same address on both sides (use the period comparison).

A direction ("higher", "lower") is stated only for a metric whose comparison is not blocked and only when both sides are
complete. Differences are descriptive, not evidence about any account. Exact integer arithmetic; no floats.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from app.core.comparison import _params
from app.schemas.api import AnalysisRecord, AnalysisStatus

SIDE_BY_SIDE_VERSION = "1.0"
RULES = [
    {"code": "failed_or_empty", "effect": "blocking", "text": "A failed analysis, or one with no result, cannot be compared."},
    {"code": "different_network", "effect": "blocking", "text": "Testnet and Mainnet records are never compared."},
    {"code": "different_asset", "effect": "blocking", "text": "Different assets are different units."},
    {"code": "different_period_length", "effect": "blocking", "text": "Version 1 requires equal period lengths: counts, volumes and estimates grow with the length of the period."},
    {"code": "different_scenario_version", "effect": "blocking_estimates", "text": "Estimates from different scenarios or versions come from different models."},
    {"code": "missing_estimate", "effect": "blocking_estimates", "text": "An estimate that could not be computed is not compared."},
    {"code": "different_parameters", "effect": "blocking_estimates", "text": "With different scenario or cost parameters a cost difference could come from the assumptions instead of the targets."},
    {"code": "different_period_start", "effect": "warning", "text": "Equal lengths but different dates: outside events may differ."},
    {"code": "partial_coverage", "effect": "warning", "text": "Partial collection: the values describe only what was collected, and no direction is stated."},
    {"code": "different_coverage", "effect": "warning", "text": "One side was collected completely and the other not."},
    {"code": "outgoing_not_on_both_sides", "effect": "warning", "text": "Payments sent by the target were collected on one side only."},
    {"code": "data_label", "effect": "warning", "text": "A side carries a data label (for example synthetic or recorded data); it is shown with that side."},
    {"code": "same_target", "effect": "warning", "text": "Both sides are the same address; the period comparison is the better tool."},
]
LIMITS = [
    "A difference between two addresses is descriptive. It is not evidence about either account and not a ranking of risk.",
    "Each estimate is the modeled cost of one stated plan under stated assumptions; it is not a proven minimum.",
    "Only the metrics shown are compared; everything else in the two reports can differ.",
]


def _res(rec: AnalysisRecord) -> dict[str, Any]:
    return rec.result or {}


def _asset(rec: AnalysisRecord) -> str:
    a = rec.request["asset"]
    return "native" if a["type"] == "native" else f"{a['code']}:{a['issuer']}"


def _period(rec: AnalysisRecord) -> tuple[datetime, datetime]:
    return datetime.fromisoformat(rec.request["start"]), datetime.fromisoformat(rec.request["end"])


def _side(rec: AnalysisRecord) -> dict[str, Any]:
    res = _res(rec)
    act = (res.get("observations") or {}).get("activity") or {}
    sc = res.get("scenario") or {}
    q = res.get("data_quality") or {}
    s, e = _period(rec)
    return {"id": rec.id, "status": rec.status.value, "network": rec.request["network"], "target": rec.request["target"], "asset": _asset(rec),
            "label": rec.request.get("label"), "start": rec.request["start"], "end": rec.request["end"], "period_seconds": int((e - s).total_seconds()),
            "coverage": q.get("coverage"), "outgoing_collected": (res.get("outgoing") or {}).get("status"),
            "scenario": f"{sc['scenario']} {sc['scenario_version']}" if sc else None, "scenario_status": sc.get("status"),
            "payment_count": act.get("payment_count"), "distinct_payers": act.get("distinct_payers"), "volume_stroops": act.get("volume_stroops"),
            "estimated_total_stroops": sc.get("estimated_total_stroops")}


def _direction(a: int | None, b: int | None) -> str | None:
    if a is None or b is None:
        return None
    return "equal" if a == b else "left_higher" if a > b else "right_higher"


def build_side_by_side(left: AnalysisRecord, right: AnalysisRecord) -> dict[str, Any]:
    issues: list[dict[str, str]] = []
    block_obs = block_est = False

    def issue(code: str, message: str, severity: str) -> None:
        nonlocal block_obs, block_est
        issues.append({"code": code, "severity": severity, "message": message})
        if severity == "blocking":
            block_obs = block_est = True
        elif severity == "blocking_estimates":
            block_est = True

    L, R = _side(left), _side(right)
    for name, rec in (("left", left), ("right", right)):
        if rec.status is AnalysisStatus.FAILED or not _res(rec).get("observations"):
            issue("failed_or_empty", f"The {name} analysis failed or has no result.", "blocking")
    if L["network"] != R["network"]:
        issue("different_network", f"Networks differ ({L['network']} vs {R['network']}).", "blocking")
    if L["asset"] != R["asset"]:
        issue("different_asset", "Assets differ; the amounts are in different units.", "blocking")
    if L["period_seconds"] != R["period_seconds"]:
        issue("different_period_length", "Period lengths differ; version 1 compares equal lengths only.", "blocking")
    elif L["start"] != R["start"]:
        issue("different_period_start", "The periods have the same length but start at different times.", "warning")
    if L["target"] == R["target"] and L["network"] == R["network"]:
        issue("same_target", "Both sides are the same address; use the period comparison.", "warning")
    partial = [n for n, s in (("left", L), ("right", R)) if s["coverage"] not in (None, "complete")]
    for n in partial:
        issue("partial_coverage", f"The {n} data collection is not complete, so its values describe only what was collected.", "warning")
    if L["coverage"] != R["coverage"] and not partial:
        issue("different_coverage", "Data coverage differs between the two sides.", "warning")
    if (L["outgoing_collected"] is None) != (R["outgoing_collected"] is None):
        issue("outgoing_not_on_both_sides", "Payments sent by the target were collected on one side only.", "warning")
    for n, s in (("left", L), ("right", R)):
        if s["label"]:
            issue("data_label", f"The {n} analysis is labelled: {s['label']}.", "warning")

    lsc, rsc = _res(left).get("scenario"), _res(right).get("scenario")
    changed: list[dict[str, Any]] = []
    if not lsc or not rsc:
        issue("missing_estimate", "At least one side has no scenario result.", "blocking_estimates")
    else:
        if L["scenario"] != R["scenario"]:
            issue("different_scenario_version", "The scenario or its version differs.", "blocking_estimates")
        if L["estimated_total_stroops"] is None or R["estimated_total_stroops"] is None:
            issue("missing_estimate", "At least one side has no complete estimate.", "blocking_estimates")
        lp, rp = _params(left), _params(right)
        changed = [{"name": k, "left": lp.get(k), "right": rp.get(k)} for k in sorted(set(lp) | set(rp)) if lp.get(k) != rp.get(k)]
        if changed:
            issue("different_parameters", "Scenario or cost parameters differ: " + ", ".join(c["name"] for c in changed) + ".", "blocking_estimates")

    both_complete = not partial and L["coverage"] is not None and R["coverage"] is not None
    metrics = []
    for key, title, est in (("payment_count", "Payments counted", False), ("distinct_payers", "Distinct payer addresses", False),
                            ("volume_stroops", "Payment volume", False), ("estimated_total_stroops", "Plan estimate", True)):
        blocked = block_est if est else block_obs
        a, b = L[key], R[key]
        compared = not blocked and a is not None and b is not None
        metrics.append({"key": key, "title": title, "kind": "calculated under assumptions" if est else "observed", "left": a, "right": b,
                        "comparable": compared, "delta": (b - a) if compared else None,
                        "direction": _direction(a, b) if compared and both_complete else None,
                        "why_not": None if compared else ("A blocking difference applies." if blocked else "A value is missing.")})
    return {"version": SIDE_BY_SIDE_VERSION, "left": L, "right": R, "observations_comparable": not block_obs, "estimates_comparable": not block_est,
            "issues": issues, "parameter_differences": changed, "metrics": metrics, "rules": RULES, "limits": LIMITS,
            "note": "Both reports stay as they are; this view only places them next to each other under the rules above."}
