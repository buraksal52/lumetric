"""Step-by-step calculation trace (TRACE-01), built from a stored scenario result and relationship report.

Nothing is recomputed from scratch: it re-reads the plan steps, cost components and assumptions already in the result,
attributes the per-operation fee to each step (operations x fee; exact because the model charges fees per operation),
links each component to the steps and assumptions it rests on, lists unknown inputs, and keeps observed fees (fee lookups
on the target's incoming transactions) apart from the scenario-estimated fees. Values the model does not compute (for example
opportunity cost per step) are reported as not available, never as zero.
"""
from __future__ import annotations

from typing import Any

# which plan steps and assumptions each component rests on (by name / step kind)
_COMPONENT_LINKS = {
    "transaction_fees": {"steps": "all_with_operations", "assumptions": ["payers_hold_fee_xlm", "fees_inside_fee_component"]},
    "capital_opportunity_cost": {"steps": ["funding"], "assumptions": ["immediate_return", "payment_amounts", "funds_return_possible"]},
    "reserve_opportunity_cost": {"steps": ["create_account"], "assumptions": ["minimum_balance_rule", "base_reserve_is_input"]},
    "reserve_nonrecoverable": {"steps": ["create_account"], "assumptions": ["minimum_balance_rule", "base_reserve_is_input"]},
    "unrecovered_transfers": {"steps": ["payment"], "assumptions": ["target_not_controlled", "recovery_by_target_owner"]},
}


def build_trace(scenario: dict[str, Any] | None, relationships: dict[str, Any] | None) -> dict[str, Any] | None:
    if not scenario:
        return None
    plan = scenario["plan"]
    fee = (scenario.get("cost_parameters") or {}).get("base_fee_stroops_per_operation")
    names = {a["name"] for a in scenario.get("assumptions", [])}

    steps = []
    for i, st in enumerate(plan["steps"], start=1):
        steps.append({"index": i, "kind": st["kind"], "description": st["description"], "operation_count": st["operation_count"],
                      "amount_stroops_in_scenario_asset": st.get("amount_stroops"), "basis": st["basis"],
                      "fee_stroops": None if fee is None else st["operation_count"] * fee,
                      "fee_note": "unknown: base_fee_stroops_per_operation not provided" if fee is None else "operation_count x base_fee_stroops_per_operation"})

    comps = []
    for c in scenario["costs"]["components"]:
        link = _COMPONENT_LINKS.get(c["name"], {"steps": [], "assumptions": []})
        if link["steps"] == "all_with_operations":
            used = [s["index"] for s in steps if s["operation_count"] > 0]
        else:
            used = [s["index"] for s in steps if s["kind"] in link["steps"]]
        comps.append({"name": c["name"], "amount": c["amount_stroops"], "unit": c["unit"],
                      "status": "unknown" if c["amount_stroops"] is None else "computed",
                      "basis": c["basis"], "formula": c["formula"], "inputs": c["inputs"], "intermediate": c["intermediate"],
                      "missing_inputs": list(c.get("missing", [])), "note": c.get("note"),
                      "uses_step_indexes": used, "uses_assumptions": [a for a in link["assumptions"] if a in names]})

    assumed_zero = list(scenario["costs"].get("assumed_zero", []))
    unknown_inputs = [{"input": m, "state": "missing", "effect": "no total is reported"} for m in scenario.get("missing_inputs", [])]
    unknown_inputs += [{"input": n, "state": "not provided; zero assumed", "effect": "included as 0 and disclosed; the real cost may be higher"}
                       for n in assumed_zero]

    est_fee = next((c for c in comps if c["name"] == "transaction_fees"), None)
    obs = None
    if relationships:
        looked = relationships["transactions_total"] - len(relationships["transactions_fee_unknown"]) - relationships["transactions_not_looked_up"]
        obs = {"fee_charged_stroops": sum(f["fee_charged_stroops"] for f in relationships["fee_payers"]),
               "transactions_with_known_fee": looked, "transactions_total": relationships["transactions_total"],
               "complete": looked == relationships["transactions_total"],
               "source": "Horizon /transactions/{hash} fee_charged, each transaction once"}
    fee_comparison = {
        "observed": obs,
        "scenario_estimated": None if est_fee is None else {"fee_stroops": est_fee["amount"], "total_operations": plan["total_operations"]},
        "like_for_like": False,
        "note": ("Observed fees are those paid for the target's incoming payment transactions in the period. The estimate covers every operation of the "
                 "hypothetical plan (funding, payments, returns, consolidation, and others). They cover different operations and must not be compared as equals."),
    }

    amounts = [c["amount"] for c in comps]
    total = scenario.get("estimated_total_stroops")
    reconciliation = {
        "components_sum": None if any(a is None for a in amounts) else sum(amounts),
        "reported_total": total,
        "components_sum_equals_total": (None if total is None or any(a is None for a in amounts) else sum(amounts) == total),
        "step_fees_sum": None if fee is None else sum(s["fee_stroops"] for s in steps),
        "step_fees_equal_fee_component": (None if est_fee is None or est_fee["amount"] is None or fee is None
                                          else sum(s["fee_stroops"] for s in steps) == est_fee["amount"]),
    }
    return {"trace_version": "0.1.0", "scenario": scenario["scenario"], "scenario_version": scenario["scenario_version"],
            "status": scenario["status"], "unit": scenario["unit"], "all_steps_hypothetical": True,
            "steps": steps, "components": comps, "unknown_inputs": unknown_inputs, "fee_comparison": fee_comparison,
            "reconciliation": reconciliation,
            "not_modeled": ["opportunity cost per step (it is one whole-plan component)", "surge pricing, Soroban resource fees and failed attempts"]}
