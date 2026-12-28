"""Scenario result with validation / missing-input status (MODEL-03).

Status values:
- ``complete``: every critical parameter is present and the observation data coverage was complete. This still
  means "model estimate under stated assumptions", never a proven minimum or a validated attack.
- ``partial_data``: all parameters present but the observations came from partial collection.
- ``missing_inputs``: at least one critical parameter is missing; NO total is reported.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict

from app.core.costs import COST_UNIT, CostBreakdown, CostParameters, ExtraCosts, compute_costs
from app.core.scenarios.controlled_target import (Assumption, Basis, Observations, ScenarioParameters, ScenarioPlan,
                                                  build_plan)
from app.schemas.analysis import Coverage

RESULT_SCHEMA_VERSION = "0.1.0"
STATEMENT = ("Estimated cost of one defined imitation plan under the stated assumptions. It is not a proven minimum, "
             "not evidence that the target did this, and not a safety guarantee.")


class ResultStatus(str, Enum):
    COMPLETE = "complete"
    PARTIAL_DATA = "partial_data"
    MISSING_INPUTS = "missing_inputs"


class ScenarioResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: str = RESULT_SCHEMA_VERSION
    scenario: str
    scenario_version: str
    status: ResultStatus
    estimated_total_stroops: int | None
    unit: str = COST_UNIT
    missing_inputs: tuple[str, ...]
    data_coverage: Coverage
    observations: Observations
    plan: ScenarioPlan
    cost_parameters: CostParameters
    costs: CostBreakdown
    assumptions: tuple[Assumption, ...]
    feasibility_validated: bool
    warnings: tuple[str, ...]
    statement: str = STATEMENT


def evaluate_scenario(obs: Observations, params: ScenarioParameters, cost_params: CostParameters,
                      data_coverage: Coverage) -> ScenarioResult:
    if data_coverage is Coverage.FAILED:
        raise ValueError("data collection failed; there are no observations to evaluate")
    return evaluate_plan(build_plan(obs, params), cost_params, data_coverage)


def evaluate_plan(plan: ScenarioPlan, cost_params: CostParameters, data_coverage: Coverage,
                  extra: ExtraCosts | None = None) -> ScenarioResult:
    """Cost and status for any scenario plan (shared by all scenarios)."""
    if data_coverage is Coverage.FAILED:
        raise ValueError("data collection failed; there are no observations to evaluate")
    obs = plan.observations
    costs = compute_costs(plan, cost_params, extra)
    missing = tuple(dict.fromkeys([*plan.missing_parameters, *costs.missing_critical]))
    warnings = list(costs.warnings)

    if missing:
        status, total = ResultStatus.MISSING_INPUTS, None
        warnings.append("Critical inputs are missing (" + ", ".join(missing) + "); no complete estimate is reported.")
    elif data_coverage is Coverage.PARTIAL:
        status, total = ResultStatus.PARTIAL_DATA, costs.total_stroops
        warnings.append("Observations come from partial data collection; this is not a complete estimate.")
    else:
        status, total = ResultStatus.COMPLETE, costs.total_stroops
    if any(f.status == "unverified" for f in plan.feasibility):
        warnings.append("Plan feasibility is unverified (see feasibility checklist).")

    assumptions = (*plan.assumptions, *(
        Assumption(name=f"{n}_assumed_zero", basis=Basis.ASSUMED,
                   statement=f"{n} not provided; zero is assumed and does not prove the real cost is zero.")
        for n in costs.assumed_zero))
    return ScenarioResult(
        scenario=plan.name, scenario_version=plan.version, status=status, estimated_total_stroops=total,
        missing_inputs=missing, data_coverage=data_coverage, observations=obs, plan=plan, cost_parameters=cost_params, costs=costs,
        assumptions=tuple(assumptions), feasibility_validated=all(f.status != "unverified" for f in plan.feasibility),
        warnings=tuple(warnings))
