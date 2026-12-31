"""Sponsored-fee scenario (MODEL-05), version 0.1.0.

Same operations as the controlled-target plan, but a third-party *sponsor* pays the transaction fees (for example
through fee-bump transactions). Sponsorship moves who pays; it does not remove the cost. The result therefore reports
three numbers separately: the cost borne by the actor, the fees borne by the sponsor, and the cost the actor would bear
if no sponsor were available (the alternative). Whether a sponsor exists and agrees is an input, never a finding:
``sponsor_access`` is None (missing -> no actor cost reported), True or False. The sponsorship is always unvalidated:
no sponsor was contacted and no sponsored transaction was executed by this engine.
Reserve sponsorship (``begin_sponsoring_future_reserves``) is not modeled here.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict

from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.result import ResultStatus, ScenarioResult, evaluate_scenario
from app.schemas.analysis import Coverage

SCENARIO_NAME = "sponsored_fee"
SCENARIO_VERSION = "0.2.0"
STATEMENT = ("Estimated split of costs for one defined plan if a third party pays the transaction fees. The sponsor still "
             "bears those fees; this is not a proven minimum, not evidence about the target, and the sponsorship is unvalidated.")


class SponsorParameters(BaseModel):
    model_config = ConfigDict(frozen=True)

    sponsor_access: bool | None = None  # None = not provided; never defaulted


class Prerequisite(BaseModel):
    model_config = ConfigDict(frozen=True)

    item: str
    status: str  # "assumed" | "not_available" | "missing" ; never "verified" in this version
    note: str


class SponsoredResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    scenario: str = SCENARIO_NAME
    scenario_version: str = SCENARIO_VERSION
    status: ResultStatus
    sponsor_access: bool | None
    actor_cost_stroops: int | None
    sponsor_borne_fees_stroops: int | None
    cost_without_sponsor_stroops: int | None
    unit: str
    missing_inputs: tuple[str, ...]
    prerequisites: tuple[Prerequisite, ...]
    validation_status: str
    base: ScenarioResult
    warnings: tuple[str, ...]
    statement: str = STATEMENT


def evaluate_sponsored(obs: Observations, params: ScenarioParameters, cost_params: CostParameters,
                       data_coverage: Coverage, sponsor: SponsorParameters) -> SponsoredResult:
    base = evaluate_scenario(obs, params, cost_params, data_coverage)
    fees = next(c.amount_stroops for c in base.costs.components if c.name == "transaction_fees")
    missing = list(base.missing_inputs)
    warnings = list(base.warnings)
    if sponsor.sponsor_access is None:
        missing.append("sponsor_access")
        warnings.append("It is not stated whether a sponsor is available; no sponsored actor cost is reported.")

    if sponsor.sponsor_access is None:
        prereq_status, note = "missing", "Not provided."
    elif sponsor.sponsor_access:
        prereq_status, note = "assumed", "Stated by the user; no sponsor was contacted or verified."
    else:
        prereq_status, note = "not_available", "The user states no sponsor is available; the alternative cost applies."
    prerequisites = (
        Prerequisite(item="A sponsor account exists, holds enough XLM, and agrees to pay fees for the actor's transactions",
                     status=prereq_status, note=note),
        Prerequisite(item="The sponsor signs each fee-bump (or otherwise authorizes the fees) for every operation in the plan",
                     status="assumed" if sponsor.sponsor_access else prereq_status,
                     note="Sponsor consent per transaction is not modeled and not verified."),
        Prerequisite(item="Any price the sponsor charges the actor", status="assumed",
                     note="Enter it as external_service_stroops; if omitted, zero is a disclosed assumption."),
    )

    total = base.estimated_total_stroops
    if missing and (sponsor.sponsor_access is None or base.status is ResultStatus.MISSING_INPUTS):
        status = ResultStatus.MISSING_INPUTS
        actor = sponsor_fees = None
    else:
        status = base.status
        if sponsor.sponsor_access:
            sponsor_fees = fees
            actor = total - fees
        else:
            sponsor_fees, actor = 0, total
    warnings.append("Sponsorship is unvalidated; the fees are still paid by someone, only not by the actor.")
    if sponsor.sponsor_access:
        warnings.append("Fee-bump overhead is not included: on Testnet (demo/experiments/model05_07-results.json) wrapping one single-operation "
                        "transaction in a fee-bump charged the sponsor 200 stroops at a base fee of 100, i.e. one extra operation fee per wrapped "
                        "transaction. The sponsor-borne figure here counts only the plan's own operations.")
    return SponsoredResult(
        status=status, sponsor_access=sponsor.sponsor_access, actor_cost_stroops=actor,
        sponsor_borne_fees_stroops=sponsor_fees, cost_without_sponsor_stroops=total, unit=base.unit,
        missing_inputs=tuple(dict.fromkeys(missing)), prerequisites=prerequisites, validation_status="unvalidated",
        base=base, warnings=tuple(warnings))
