"""Parameter sensitivity within one scenario version (MODEL-04).

Recalculates with changed parameters over the same observations and scenario version and returns a *separate*
result. The original ScenarioResult is immutable and never modified. A parameter variation is not a different
attack scenario and does not validate feasibility.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict

from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import SCENARIO_VERSION, ScenarioParameters
from app.core.scenarios.result import ScenarioResult, evaluate_scenario


class ParameterChange(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    group: str  # "scenario" | "cost"
    before: str
    after: str


class SensitivityResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    scenario: str
    scenario_version: str
    data_coverage: str
    original_total_stroops: int | None
    new: ScenarioResult
    delta_stroops: int | None
    changed: tuple[ParameterChange, ...]
    unchanged: dict[str, str]
    observations_unchanged: bool
    no_effect: tuple[str, ...] = ()   # changed parameters that, alone, leave the estimate as it was for this scenario
    notes: tuple[str, ...]


def _flat(sp: ScenarioParameters, cp: CostParameters) -> dict[str, tuple[str, Any]]:
    out = {k: ("scenario", v) for k, v in sp.__dict__.items()}
    out.update({k: ("cost", v) for k, v in cp.__dict__.items()})
    return out


def run_sensitivity(original: ScenarioResult, changes: dict[str, Any]) -> SensitivityResult:
    if original.scenario_version != SCENARIO_VERSION:
        raise ValueError(f"original used scenario version {original.scenario_version}, engine is {SCENARIO_VERSION}; "
                         "sensitivity must stay within one scenario version")
    sp, cp = original.plan.parameters, original.cost_parameters
    flat = _flat(sp, cp)
    unknown = set(changes) - set(flat)
    if unknown:
        raise ValueError(f"unknown parameter(s): {', '.join(sorted(unknown))}")
    sp_changes = {k: v for k, v in changes.items() if flat[k][0] == "scenario"}
    cp_changes = {k: v for k, v in changes.items() if flat[k][0] == "cost"}
    new_sp = ScenarioParameters.model_validate({**sp.model_dump(), **sp_changes})
    new_cp = CostParameters.model_validate({**cp.model_dump(), **cp_changes})
    new = evaluate_scenario(original.observations, new_sp, new_cp, original.data_coverage)

    new_flat = _flat(new_sp, new_cp)
    changed = tuple(ParameterChange(name=k, group=g, before=str(v), after=str(new_flat[k][1]))
                    for k, (g, v) in flat.items() if v != new_flat[k][1])
    changed_names = {c.name for c in changed}
    unchanged = {k: str(v) for k, (_, v) in flat.items() if k not in changed_names}
    delta = (new.estimated_total_stroops - original.estimated_total_stroops
             if new.estimated_total_stroops is not None and original.estimated_total_stroops is not None else None)
    no_effect: list[str] = []
    for c in changed:
        alone_sp = ScenarioParameters.model_validate({**sp.model_dump(), **({c.name: changes[c.name]} if c.name in sp_changes else {})})
        alone_cp = CostParameters.model_validate({**cp.model_dump(), **({c.name: changes[c.name]} if c.name in cp_changes else {})})
        alone = evaluate_scenario(original.observations, alone_sp, alone_cp, original.data_coverage)
        if alone.estimated_total_stroops == original.estimated_total_stroops:
            no_effect.append(c.name)
    notes = ["Same observations, data coverage and scenario version; only the listed parameters differ.",
             "A parameter variation does not validate a different attack scenario or the plan's feasibility."]
    if not changed:
        notes.append("No effective change: supplied values equal the original parameters.")
    if delta is None:
        notes.append("Delta unavailable because one side lacks a complete estimate (missing inputs).")
    return SensitivityResult(scenario=original.scenario, scenario_version=original.scenario_version,
                             data_coverage=original.data_coverage.value,
                             original_total_stroops=original.estimated_total_stroops, new=new, delta_stroops=delta,
                             changed=changed, unchanged=unchanged, observations_unchanged=True, no_effect=tuple(no_effect), notes=tuple(notes))
