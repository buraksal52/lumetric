"""Third-party target scenario (MODEL-07), version 0.1.0.

The actor controls the payer accounts but NOT the target, so money sent to the target is not returned by the actor.
The plan is: (trustlines for issued assets), fund each payer with exactly the sum of its payments, make the payments.
There are no return or consolidation steps and no recoverable float, so no capital opportunity cost is computed.
The transferred volume is an expense: ``unrecovered_transfers`` = volume x (1 - recovered_fraction), converted to XLM
with an explicit rate for issued assets. ``recovered_fraction`` (share the target's owner gives back) is an input; if
omitted, zero is a disclosed assumption. Partial recovery, refunds or later resale of what the target holds are not
modeled beyond that single fraction. Reproduces payment count, unique payers and volume only.
"""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.core.costs import CostComponent, CostParameters, ExtraCosts, RateOrigin, _round
from app.core.scenarios.controlled_target import (Assumption, Basis, FeasibilityItem, Observations, PlanStep,
                                                  ReproducedMetrics, ScenarioParameters, ScenarioPlan, StepKind,
                                                  payment_amounts)
from app.core.scenarios.result import ScenarioResult, evaluate_plan
from app.schemas.analysis import AssetType, Coverage

SCENARIO_NAME = "third_party_target"
SCENARIO_VERSION = "0.1.0"


class ThirdPartyParameters(BaseModel):
    model_config = ConfigDict(frozen=True)

    payers_needing_trustline: int | None = Field(default=None, ge=0, description="issued assets only")
    recovered_fraction: Decimal | None = Field(default=None, ge=0, le=1, description="share of the volume given back; None = assumed 0")


def build_third_party_plan(obs: Observations, params: ThirdPartyParameters) -> ScenarioPlan:
    p, n, v = obs.payment_count, obs.unique_payers, obs.volume_stroops
    if p == 0:
        if n or v:
            raise ValueError("no payments but non-zero payers or volume")
    elif not 1 <= n <= p:
        raise ValueError("unique payers must be between 1 and payment count")
    payment_amounts(p, v)  # validates at least 1 stroop per payment
    issued = obs.asset.type is not AssetType.NATIVE
    missing = ["payers_needing_trustline"] if issued and params.payers_needing_trustline is None else []

    steps: list[PlanStep] = []
    if issued and params.payers_needing_trustline:
        steps.append(PlanStep(kind=StepKind.TRUSTLINE_SETUP, operation_count=params.payers_needing_trustline, basis=Basis.PARAMETER,
                              description="Payers without a trustline to the asset add one (change_trust)"))
    if p:
        steps.append(PlanStep(kind=StepKind.FUNDING, operation_count=n, amount_stroops=v,
                              description="Actor's funder sends each payer exactly the sum of that payer's payments"))
        steps.append(PlanStep(kind=StepKind.PAYMENT, operation_count=p, amount_stroops=v,
                              description="Payments payer -> target in the same asset; counts and total match the observation"))
    assumptions = (
        Assumption(name="target_not_controlled", basis=Basis.ASSUMED,
                   statement="The actor does not control the target; funds sent to it are not returned by the actor."),
        Assumption(name="controls_payers", basis=Basis.ASSUMED,
                   statement="The actor already controls the payer accounts; account creation and reserves are out of scope (see new_account)."),
        Assumption(name="payers_hold_fee_xlm", basis=Basis.ASSUMED,
                   statement="Payers hold enough native balance for fees and reserves; not costed or checked here."),
        Assumption(name="payment_amounts", basis=Basis.ASSUMED,
                   statement="Volume is split evenly (remainder as +1 stroop on first payments); the historical amount distribution is not reproduced."),
        Assumption(name="no_recoverable_float", basis=Basis.ASSUMED,
                   statement="Every payer is funded with exactly what it pays, so nothing is locked and recovered; no opportunity cost is computed."),
        Assumption(name="recovery_by_target_owner", basis=Basis.PARAMETER,
                   statement="Only the single input recovered_fraction models money given back by the target's owner; other recovery routes are not modeled."),
    )
    feasibility = (
        FeasibilityItem(item="Operation count and fees per step under real Stellar rules", status="unverified",
                        note="Fees are charged per operation; batching and the 100-operation limit are not modeled."),
        FeasibilityItem(item="Target accepts the payments (exists, trustline for issued assets, not rejecting)", status="unverified",
                        note="The target is third-party; its ability and willingness to receive were not checked."),
        FeasibilityItem(item="Plan executed on Testnet", status="unverified",
                        note="No plan from this engine has been executed; a working example would not prove a minimum."),
    )
    limitations = (
        "This is one defined plan; the cost of other plans may be lower or higher. It is not a proven global minimum.",
        "Aggregate metrics are matched; historical addresses, timing, daily shape and amount distribution are not.",
        "A reproduced metric does not mean the target performed this plan or that its activity was fake.",
        "The transferred volume is treated as spent; what a third party does with it is outside the model.",
    )
    return ScenarioPlan(
        name=SCENARIO_NAME, version=SCENARIO_VERSION, observations=obs,
        parameters=ScenarioParameters(payers_needing_trustline=params.payers_needing_trustline, lock_days=None, consolidate_at_end=False),
        assumptions=assumptions, steps=tuple(steps),
        reproduced=ReproducedMetrics(payment_count=p, unique_payers=n, volume_stroops=v),
        locked_capital_stroops=0, total_operations=sum(s.operation_count for s in steps), missing_parameters=tuple(missing),
        feasibility=feasibility, limitations=limitations)


def _extra(obs: Observations, params: ThirdPartyParameters, cp: CostParameters) -> ExtraCosts:
    frac = params.recovered_fraction
    assumed_zero: list[str] = []
    if frac is None:
        frac = Decimal(0)
        assumed_zero.append("recovered_fraction")
    spent = Decimal(obs.volume_stroops) * (1 - frac)
    inputs = {"volume_stroops": str(obs.volume_stroops), "recovered_fraction": str(frac), "asset": obs.asset.key}
    formula = "volume x (1 - recovered_fraction) [x xlm_per_asset_unit if asset is not native]"
    warnings: list[str] = []
    issued = obs.asset.type is not AssetType.NATIVE
    if issued and cp.conversion is None:
        comp = CostComponent(name="unrecovered_transfers", amount_stroops=None, basis=Basis.ASSUMED, formula=formula,
                             inputs=inputs, intermediate={}, missing=("conversion",))
        return ExtraCosts(components=(comp,), missing_critical=("conversion",), assumed_zero=tuple(assumed_zero))
    inter = {"in_asset_stroops_exact": str(spent)}
    if issued:
        spent *= cp.conversion.xlm_per_asset_unit
        inter["conversion"] = (f"{cp.conversion.xlm_per_asset_unit} XLM per unit, origin={cp.conversion.origin.value}, "
                               f"source={cp.conversion.source}, as_of={cp.conversion.as_of.isoformat() if cp.conversion.as_of else None}")
        if cp.conversion.origin is RateOrigin.MANUAL:
            warnings.append("Conversion rate was entered manually; it is not a verified market price.")
        if cp.conversion.as_of is None:
            warnings.append("Conversion rate has no timestamp.")
    inter["xlm_stroops_exact"] = str(spent)
    comp = CostComponent(name="unrecovered_transfers", amount_stroops=_round(spent), basis=Basis.ASSUMED, formula=formula,
                         inputs=inputs, intermediate=inter,
                         note="Principal sent to a target the actor does not control; counted as spent.")
    return ExtraCosts(components=(comp,), assumed_zero=tuple(assumed_zero), warnings=tuple(warnings))


def evaluate_third_party(obs: Observations, params: ThirdPartyParameters, cost_params: CostParameters,
                         data_coverage: Coverage) -> ScenarioResult:
    plan = build_third_party_plan(obs, params)
    return evaluate_plan(plan, cost_params, data_coverage, _extra(obs, params, cost_params))
