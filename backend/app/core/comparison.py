"""Compare two stored analyses and say whether the comparison is meaningful (REPORT-02).

Observations and estimates are judged separately: volumes of different assets, networks or targets are not
comparable; estimates are additionally not comparable across scenario versions or different parameters
(including conversion rates). Differences are always shown; incompatibility is a warning, never hidden.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from app.schemas.api import AnalysisRecord, AnalysisStatus


def _res(rec: AnalysisRecord) -> dict[str, Any]:
    return rec.result or {}


def _period(rec: AnalysisRecord) -> tuple[datetime, datetime]:
    return datetime.fromisoformat(rec.request["start"]), datetime.fromisoformat(rec.request["end"])


def _metric(a: Any, b: Any) -> dict[str, Any]:
    return {"left": a, "right": b, "delta": (b - a) if isinstance(a, int) and isinstance(b, int) else None}


def _params(rec: AnalysisRecord) -> dict[str, str]:
    sc = _res(rec).get("scenario")
    src = sc["plan"]["parameters"] if sc else rec.request.get("scenario", {})
    cost = sc["cost_parameters"] if sc else rec.request.get("costs", {})
    flat = {f"scenario.{k}": str(v) for k, v in src.items()}
    flat.update({f"costs.{k}": str(v) for k, v in cost.items()})
    return flat


def compare_records(left: AnalysisRecord, right: AnalysisRecord) -> dict[str, Any]:
    issues: list[dict[str, str]] = []
    obs_block: list[str] = []
    est_block: list[str] = []

    def issue(code: str, msg: str, severity: str = "warning", blocks: str | None = None) -> None:
        issues.append({"code": code, "severity": severity, "message": msg})
        if blocks in ("obs", "both"):
            obs_block.append(code)
        if blocks in ("est", "both"):
            est_block.append(code)

    lq, rq = _res(left).get("data_quality"), _res(right).get("data_quality")
    for side, rec in (("left", left), ("right", right)):
        if rec.status is AnalysisStatus.FAILED:
            issue(f"{side}_failed", f"The {side} analysis failed; it has no observations to compare.", "blocking", "both")
        elif rec.status is not AnalysisStatus.COMPLETE:
            reasons = rec.error or "incomplete"
            issue(f"{side}_not_complete", f"The {side} analysis is {rec.status.value} ({reasons}); its values are not complete.", "warning", "both")
    lr, rr = left.request, right.request
    if lr["network"] != rr["network"]:
        issue("different_network", f"Networks differ ({lr['network']} vs {rr['network']}).", "blocking", "both")
    if lr["target"] != rr["target"]:
        issue("different_target", "Targets differ; this is not a period comparison for one address.", "blocking", "both")
    if lr["asset"] != rr["asset"]:
        issue("different_asset", "Assets differ; amounts are in different units and cannot be compared.", "blocking", "both")
    (ls, le), (rs, re_) = _period(left), _period(right)
    if (le - ls) != (re_ - rs):
        issue("different_period_length", f"Period lengths differ ({le - ls} vs {re_ - rs}); totals are not per-day comparable.", "warning", "est")
    if ls < re_ and rs < le:
        issue("overlapping_periods", "The periods overlap; the same payments may be counted on both sides.", "warning")

    lsc, rsc = _res(left).get("scenario"), _res(right).get("scenario")
    if lsc and rsc:
        if (lsc["scenario"], lsc["scenario_version"]) != (rsc["scenario"], rsc["scenario_version"]):
            issue("different_scenario_version", "Scenario or its version differs; estimates come from different models.", "blocking", "est")
        if lsc["status"] != rsc["status"]:
            issue("different_result_status", f"Result statuses differ ({lsc['status']} vs {rsc['status']}).", "warning", "est")
        if lsc["estimated_total_stroops"] is None or rsc["estimated_total_stroops"] is None:
            issue("missing_estimate", "At least one side has no complete estimate (missing inputs).", "blocking", "est")
    else:
        issue("missing_scenario", "At least one side has no scenario result.", "blocking", "est")
    lp, rp = _params(left), _params(right)
    changed = [{"name": k, "left": lp.get(k), "right": rp.get(k)} for k in sorted(set(lp) | set(rp)) if lp.get(k) != rp.get(k)]
    if changed:
        issue("different_parameters", "Scenario or cost parameters differ: " + ", ".join(c["name"] for c in changed) + ".", "warning", "est")
    if any(c["name"].startswith("costs.conversion") for c in changed):
        issue("different_conversion_rate", "Conversion rate or its origin differs.", "warning", "est")
    for side, q in (("left", lq), ("right", rq)):
        if q and q["coverage"] != "complete":
            issue(f"{side}_partial_coverage", f"The {side} data coverage is {q['coverage']}.", "warning", "both")
    if lq and rq and lq["coverage"] != rq["coverage"]:
        issue("different_coverage", "Data coverage differs between the analyses.", "warning")

    la = _res(left).get("observations", {}).get("activity", {})
    ra = _res(right).get("observations", {}).get("activity", {})
    metrics = {k: _metric(la.get(k), ra.get(k)) for k in ("payment_count", "distinct_payers", "volume_stroops")}
    metrics["estimated_total_stroops"] = _metric(lsc and lsc["estimated_total_stroops"], rsc and rsc["estimated_total_stroops"])
    return {
        "left": {"id": left.id, "status": left.status.value, "start": lr["start"], "end": lr["end"]},
        "right": {"id": right.id, "status": right.status.value, "start": rr["start"], "end": rr["end"]},
        "observations_comparable": not obs_block,
        "estimates_comparable": not est_block,
        "issues": issues,
        "parameter_differences": changed,
        "metrics": metrics,
        "note": "Differences are descriptive. A change between periods is not evidence of manipulation.",
    }
