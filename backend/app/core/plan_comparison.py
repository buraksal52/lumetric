"""Compare existing scenario results on one observation (PLANCMP-01).

Not an optimizer: it never searches for plans; it only lines up results that the existing engines produced
(controlled_target, sponsored_fee, new_account, third_party_target) and says which are directly comparable.

Rules:
- A plan whose required parameter is missing has no cost and is excluded from any ranking.
- Rows are comparable only if they have a cost, the same cost meaning (``total_cost`` = everything the actor spends or locks
  in that plan; the sponsored-fee result reports the actor's cost *excluding* fees a sponsor pays), the same unit, the same
  observation and the same data coverage.
- A lowest estimate is named only among two or more comparable rows, and is never a global minimum or a safety statement.
"""
from __future__ import annotations

from typing import Any

from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.new_account import NewAccountParameters, evaluate_new_account
from app.core.scenarios.result import ResultStatus, ScenarioResult, evaluate_scenario
from app.core.scenarios.sponsored_fee import SponsoredResult, SponsorParameters, evaluate_sponsored
from app.core.scenarios.third_party_target import ThirdPartyParameters, evaluate_third_party
from app.schemas.analysis import Coverage

STATEMENT = ("This lists only the plans that were evaluated. A lower estimate among them is not the lowest possible cost, "
             "not a proof about other methods, and not a safety guarantee.")


def _row_from_result(r: ScenarioResult) -> dict[str, Any]:
    return {"plan": r.scenario, "version": r.scenario_version, "status": r.status.value, "cost_stroops": r.estimated_total_stroops,
            "cost_meaning": "total_cost", "unit": r.unit, "data_coverage": r.data_coverage.value,
            "assumptions": [a.name for a in r.assumptions], "missing_inputs": list(r.missing_inputs),
            "validation": "unverified" if not r.feasibility_validated else "verified",
            "observations": r.observations.model_dump(mode="json"), "warnings": list(r.warnings), "extra": {}}


def _row_from_sponsored(r: SponsoredResult) -> dict[str, Any]:
    row = _row_from_result(r.base)
    row.update(plan=r.scenario, version=r.scenario_version, status=r.status.value, cost_stroops=r.actor_cost_stroops,
               cost_meaning="actor_cost_excluding_sponsor_paid_fees", missing_inputs=list(r.missing_inputs),
               validation=r.validation_status, warnings=list(r.warnings),
               extra={"sponsor_borne_fees_stroops": r.sponsor_borne_fees_stroops, "cost_without_sponsor_stroops": r.cost_without_sponsor_stroops,
                      "sponsor_access": r.sponsor_access})
    return row


def compare_plans(results: list[ScenarioResult | SponsoredResult], not_evaluated: list[str] | None = None) -> dict[str, Any]:
    rows = [_row_from_sponsored(r) if isinstance(r, SponsoredResult) else _row_from_result(r) for r in results]
    not_comparable: list[dict[str, str]] = []
    candidates = []
    for row in rows:
        if row["cost_stroops"] is None:
            not_comparable.append({"plan": row["plan"], "reason": "no cost reported (missing inputs: " + ", ".join(row["missing_inputs"] or ["unknown"]) + ")"})
        elif row["cost_meaning"] != "total_cost":
            not_comparable.append({"plan": row["plan"], "reason": f"cost means {row['cost_meaning']}; it is not a total cost, see extra.cost_without_sponsor_stroops"})
        else:
            candidates.append(row)
    lowest = None
    comparable: list[dict[str, Any]] = []
    if candidates:
        ref = candidates[0]
        for row in candidates:
            if row["unit"] != ref["unit"]:
                not_comparable.append({"plan": row["plan"], "reason": f"unit {row['unit']} differs from {ref['unit']}"})
            elif row["observations"] != ref["observations"]:
                not_comparable.append({"plan": row["plan"], "reason": "evaluated on a different observation"})
            elif row["data_coverage"] != ref["data_coverage"]:
                not_comparable.append({"plan": row["plan"], "reason": f"data coverage {row['data_coverage']} differs from {ref['data_coverage']}"})
            else:
                comparable.append(row)
    if len(comparable) >= 2:
        best = min(comparable, key=lambda r: (r["cost_stroops"], r["plan"]))
        lowest = {"plan": best["plan"], "cost_stroops": best["cost_stroops"], "among": [r["plan"] for r in comparable],
                  "statement": f"Lowest estimate among the compared plans only ({', '.join(r['plan'] for r in comparable)})."}
    return {"comparison_version": "0.1.0", "rows": rows, "comparable_plans": [r["plan"] for r in comparable],
            "not_comparable": not_comparable, "not_evaluated": list(not_evaluated or []), "lowest_among_compared": lowest,
            "note_if_no_lowest": None if lowest else "Fewer than two directly comparable plans with a cost; no lowest estimate is named.",
            "statement": STATEMENT}


def evaluate_plans(obs: Observations, coverage: Coverage, cost_params: CostParameters, *,
                   controlled: ScenarioParameters | None = None, sponsored: tuple[ScenarioParameters, SponsorParameters] | None = None,
                   new_account: NewAccountParameters | None = None, third_party: ThirdPartyParameters | None = None) -> dict[str, Any]:
    """Run the engines whose parameter sets were supplied (others are listed as not evaluated) and compare them."""
    results: list[ScenarioResult | SponsoredResult] = []
    skipped: list[str] = []
    if controlled is not None:
        results.append(evaluate_scenario(obs, controlled, cost_params, coverage))
    else:
        skipped.append("controlled_target")
    if sponsored is not None:
        results.append(evaluate_sponsored(obs, sponsored[0], cost_params, coverage, sponsored[1]))
    else:
        skipped.append("sponsored_fee")
    if new_account is not None:
        results.append(evaluate_new_account(obs, new_account, cost_params, coverage))
    else:
        skipped.append("new_account")
    if third_party is not None:
        results.append(evaluate_third_party(obs, third_party, cost_params, coverage))
    else:
        skipped.append("third_party_target")
    return compare_plans(results, skipped)
