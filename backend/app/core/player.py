"""Scenario player data (PLAY-01): the stored plan as ordered, hypothetical steps a frontend can step through.

Only plan facts are shown. Observed transactions are never mixed into the steps. A cumulative fee exists only when the
per-operation fee is known (cumulative operations x fee); step-level opportunity cost is not modeled and is reported as
not available. Unknown values are ``None`` with an explanatory field, never zero.
"""
from __future__ import annotations

from typing import Any


def build_player(scenario: dict[str, Any] | None) -> dict[str, Any] | None:
    if not scenario:
        return None
    plan = scenario["plan"]
    fee = (scenario.get("cost_parameters") or {}).get("base_fee_stroops_per_operation")
    asset = plan["observations"]["asset"]
    asset_key = "native" if asset["type"] == "native" else f"{asset['code']}:{asset['issuer']}"
    steps, cum = [], 0
    for i, st in enumerate(plan["steps"], start=1):
        cum += st["operation_count"]
        steps.append({
            "index": i, "kind": st["kind"], "description": st["description"], "operation_count": st["operation_count"],
            "amount_stroops": st.get("amount_stroops"), "amount_asset": asset_key if st.get("amount_stroops") is not None else None,
            "basis": st["basis"], "hypothetical": True,
            "cumulative_operations": cum,
            "cumulative_fee_stroops": None if fee is None else cum * fee,
            "cumulative_fee_note": "unknown: base_fee_stroops_per_operation not provided" if fee is None else "cumulative_operations x base_fee_stroops_per_operation (XLM stroops)",
            "opportunity_cost": "not_available_per_step"})
    return {
        "player_version": "0.1.0", "scenario": scenario["scenario"], "scenario_version": scenario["scenario_version"],
        "status": scenario["status"], "step_count": len(steps), "steps": steps,
        "totals": {"operations": plan["total_operations"], "fee_stroops": None if fee is None else plan["total_operations"] * fee,
                   "estimated_total_stroops": scenario.get("estimated_total_stroops"), "unit": scenario["unit"]},
        "observed_transactions_included": False,
        "notice": "Every step is hypothetical: it is part of a model plan, not an observed event and not a record of what the target did.",
        "assumptions": [a["name"] for a in scenario.get("assumptions", [])],
        "reproduced": plan["reproduced"],
        "feasibility_validated": scenario.get("feasibility_validated", False),
    }
