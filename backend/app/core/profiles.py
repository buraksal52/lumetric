"""Attacker profile presets (MODEL-08): low / base / high parameter sets applied through the existing sensitivity mechanism.

A profile is only a named set of parameter changes. It is evaluated by ``run_sensitivity`` over the stored observations
and scenario version, so a profile gives exactly the result of a manual sensitivity run with the same changes. There is
no sampling and no randomness (Monte Carlo ranges are a separate, deferred task, MODEL-10).

The values are EXAMPLES chosen to show how far the estimate moves; they are not market data.
"""
from __future__ import annotations

from typing import Any

from app.core.scenarios.result import ScenarioResult
from app.core.sensitivity import run_sensitivity

PROFILES_VERSION = "1.0"
NOTE = ("Example presets, not market data: edit the parameters to match your own view. Each profile changes only the "
        "listed parameters and keeps the same observations and plan.")
STATEMENT = ("On Stellar the transaction fees are small, so across profiles the estimate is driven mostly by capital cost "
             "and by what an account costs. It is the reward size, not the fee level, that drives the ratio.")

PRESETS: tuple[dict[str, Any], ...] = (
    {"name": "low", "label": "Low-cost actor",
     "description": "Cheap capital and free accounts: a low annual rate and no price per account.",
     "changes": {"annual_opportunity_rate": "0.02", "account_acquisition_stroops_per_account": 0}},
    {"name": "base", "label": "Base actor",
     "description": "A moderate annual rate and 1 XLM per payer account.",
     "changes": {"annual_opportunity_rate": "0.05", "account_acquisition_stroops_per_account": 10_000_000}},
    {"name": "high", "label": "High-cost actor",
     "description": "An expensive annual rate, 10 XLM per payer account and a doubled fee per operation (200 stroops).",
     "changes": {"annual_opportunity_rate": "0.15", "account_acquisition_stroops_per_account": 100_000_000,
                 "base_fee_stroops_per_operation": 200}},
)


def run_profiles(original: ScenarioResult) -> dict[str, Any]:
    rows = []
    for preset in PRESETS:
        s = run_sensitivity(original, dict(preset["changes"]))
        rows.append({"name": preset["name"], "label": preset["label"], "description": preset["description"],
                     "changes": dict(preset["changes"]), "status": s.new.status.value,
                     "estimated_total_stroops": s.new.estimated_total_stroops, "delta_stroops": s.delta_stroops,
                     "missing_inputs": list(s.new.missing_inputs)})
    return {"version": PROFILES_VERSION, "scenario": original.scenario, "scenario_version": original.scenario_version,
            "original_total_stroops": original.estimated_total_stroops, "profiles": rows, "note": NOTE, "statement": STATEMENT}
