"""New-account scenario (MODEL-06), version 0.1.0.

Like the controlled-target plan, but the actor must first create every payer account. Creating an account locks
reserve XLM: the minimum balance is (2 + subentries) x base reserve per account (one subentry per trustline of an
issued asset). That reserve is *recoverable* only if the accounts are merged back at the end (``merge_at_end``;
issued assets additionally need the trustline removed and the asset floats returned first). If the accounts are
not merged, the locked reserve is reported as *non-recoverable in this plan*. The two are separate cost components.
The base reserve is a network setting that can change; it is a required parameter and is never defaulted.
Fees of new payers are part of the fee component; no extra fee buffer is added. The target is assumed to exist.
"""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.core.costs import DAYS_PER_YEAR, CostComponent, CostParameters, ExtraCosts, _round
from app.core.scenarios.controlled_target import (Assumption, Basis, FeasibilityItem, Observations, PlanStep,
                                                  ScenarioParameters, ScenarioPlan, StepKind, build_plan)
from app.core.scenarios.result import ScenarioResult, evaluate_plan
from app.schemas.analysis import AssetType, Coverage

SCENARIO_NAME = "new_account"
SCENARIO_VERSION = "0.2.0"


class NewAccountParameters(BaseModel):
    model_config = ConfigDict(frozen=True)

    base_reserve_stroops: int | None = Field(default=None, gt=0, description="network base reserve; e.g. observed 5000000 on Testnet 2026-12-28")
    lock_days: Decimal | None = Field(default=None, gt=0)
    merge_at_end: bool = True
    consolidate_at_end: bool = True


class ReserveSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    accounts: int
    subentries_per_account: int
    reserve_per_account_stroops: int | None
    total_reserve_stroops: int | None
    recoverable: bool
    recoverable_locked_stroops: int | None   # returned by account merge; only its opportunity cost is an expense
    nonrecoverable_stroops: int | None       # stays locked in accounts this plan does not merge


def _issued(obs: Observations) -> bool:
    return obs.asset.type is not AssetType.NATIVE


def reserve_summary(obs: Observations, params: NewAccountParameters) -> ReserveSummary:
    n = obs.unique_payers if obs.payment_count else 0
    sub = 1 if _issued(obs) else 0
    if params.base_reserve_stroops is None:
        return ReserveSummary(accounts=n, subentries_per_account=sub, reserve_per_account_stroops=None,
                              total_reserve_stroops=None, recoverable=params.merge_at_end,
                              recoverable_locked_stroops=None, nonrecoverable_stroops=None)
    per = (2 + sub) * params.base_reserve_stroops
    total = n * per
    return ReserveSummary(accounts=n, subentries_per_account=sub, reserve_per_account_stroops=per, total_reserve_stroops=total,
                          recoverable=params.merge_at_end,
                          recoverable_locked_stroops=total if params.merge_at_end else 0,
                          nonrecoverable_stroops=0 if params.merge_at_end else total)


def build_new_account_plan(obs: Observations, params: NewAccountParameters) -> ScenarioPlan:
    if params.merge_at_end and not params.consolidate_at_end:
        raise ValueError("merging payer accounts requires returning the floats first (consolidate_at_end)")
    n = obs.unique_payers if obs.payment_count else 0
    issued = _issued(obs)
    base = build_plan(obs, ScenarioParameters(payers_needing_trustline=n if issued else None, lock_days=params.lock_days,
                                              consolidate_at_end=params.consolidate_at_end))
    steps: list[PlanStep] = []
    if n:
        steps.append(PlanStep(kind=StepKind.CREATE_ACCOUNT, operation_count=n, basis=Basis.ASSUMED,
                              description="Funder creates each payer account (create_account) with its minimum balance"))
    steps.extend(base.steps)
    if n and params.merge_at_end:
        if issued:
            steps.append(PlanStep(kind=StepKind.TRUSTLINE_REMOVAL, operation_count=n, basis=Basis.ASSUMED,
                                  description="Payers remove the asset trustline (change_trust with limit 0) once the asset balance is zero"))
        steps.append(PlanStep(kind=StepKind.ACCOUNT_MERGE, operation_count=n, basis=Basis.ASSUMED,
                              description="Payers merge into the funder account, returning their XLM including the reserve"))

    keep = {"controls_target", "payment_amounts", "immediate_return", "funds_return_possible"}
    assumptions = tuple(a for a in base.assumptions if a.name in keep) + (
        Assumption(name="payers_are_new", basis=Basis.ASSUMED,
                   statement="The payer accounts do not exist yet; the actor creates them. Historical payer identities are not reproduced."),
        Assumption(name="target_exists", basis=Basis.ASSUMED,
                   statement="The target account exists and is controlled (return of funds possible); its reserve is not counted."),
        Assumption(name="minimum_balance_rule", basis=Basis.PROTOCOL_UNVERIFIED,
                   statement="Minimum balance = (2 + subentries) x base reserve per account; one subentry per trustline. Not verified by executing a plan."),
        Assumption(name="base_reserve_is_input", basis=Basis.PARAMETER,
                   statement="The base reserve is a network setting supplied by the caller (Horizon exposes it per ledger); it can change."),
        Assumption(name="fees_inside_fee_component", basis=Basis.ASSUMED,
                   statement="Fee XLM used by new payers is covered by the transaction-fee component; no extra buffer is funded or costed. "
                             "On Testnet an account holding exactly two base reserves could not merge with its own fee (tx_insufficient_balance); "
                             "it needed a buffer of at least one fee, or a fee paid by another account (demo/experiments/model05_07-results.json)."),
    )
    feasibility = tuple(f for f in base.feasibility if not f.item.startswith("Payer and target")) + (
        FeasibilityItem(item="Account creation and reserves under real rules", status="unverified",
                        note="Creating an account with exactly two base reserves (1 XLM) worked once on Testnet; sequence numbers of new accounts and creation limits were not exercised."),
        FeasibilityItem(item="Account merge preconditions", status="unverified",
                        note="Merge needs no remaining subentries (trustlines removed) and may be blocked by other account conditions. Tested once on Testnet "
                             "for a native-only account: it works with a fee buffer or a fee paid by the funder, and fails at exactly the minimum balance."),
    )
    limitations = base.limitations + (
        "New accounts have no history; the plan does not reproduce when or how the observed payers were created.",)
    return base.model_copy(update=dict(
        name=SCENARIO_NAME, version=SCENARIO_VERSION, steps=tuple(steps), total_operations=sum(s.operation_count for s in steps),
        assumptions=assumptions, feasibility=feasibility, limitations=limitations))


def _extra(plan: ScenarioPlan, rs: ReserveSummary, np: NewAccountParameters, cp: CostParameters) -> ExtraCosts:
    if rs.accounts == 0:
        return ExtraCosts()
    if rs.total_reserve_stroops is None:
        miss = ["base_reserve_stroops"]
        name = "reserve_opportunity_cost" if rs.recoverable else "reserve_nonrecoverable"
        return ExtraCosts(components=(CostComponent(name=name, amount_stroops=None, basis=Basis.PARAMETER,
                          formula="see component", inputs={}, intermediate={}, missing=tuple(miss)),), missing_critical=tuple(miss))
    base_inputs = {"accounts": str(rs.accounts), "subentries_per_account": str(rs.subentries_per_account),
                   "reserve_per_account_stroops": str(rs.reserve_per_account_stroops), "total_reserve_stroops": str(rs.total_reserve_stroops)}
    if not rs.recoverable:
        comp = CostComponent(name="reserve_nonrecoverable", amount_stroops=rs.nonrecoverable_stroops, basis=Basis.ASSUMED,
                             formula="accounts x (2 + subentries) x base_reserve (not merged: stays locked, not returned by this plan)",
                             inputs=base_inputs, intermediate={"recoverable": "false"},
                             note="Counted in full as unrecovered by this plan; the actor still owns the accounts.")
        return ExtraCosts(components=(comp,))
    miss = []
    if cp.annual_opportunity_rate is None:
        miss.append("annual_opportunity_rate")
    if np.lock_days is None:
        miss.append("lock_days")
    formula = "recoverable reserve x annual_rate x lock_days / 365 (reserve is returned by account merge; only its time cost is an expense)"
    if miss:
        comp = CostComponent(name="reserve_opportunity_cost", amount_stroops=None, basis=Basis.PARAMETER, formula=formula,
                             inputs=base_inputs, intermediate={"recoverable": "true"}, missing=tuple(miss))
        return ExtraCosts(components=(comp,), missing_critical=tuple(miss))
    exact = Decimal(rs.recoverable_locked_stroops) * cp.annual_opportunity_rate * np.lock_days / DAYS_PER_YEAR
    comp = CostComponent(name="reserve_opportunity_cost", amount_stroops=_round(exact), basis=Basis.ASSUMED, formula=formula,
                         inputs={**base_inputs, "annual_opportunity_rate": str(cp.annual_opportunity_rate), "lock_days": str(np.lock_days)},
                         intermediate={"recoverable": "true", "xlm_stroops_exact": str(exact)},
                         note="Reserve XLM is native, so no conversion applies.")
    return ExtraCosts(components=(comp,))


def evaluate_new_account(obs: Observations, params: NewAccountParameters, cost_params: CostParameters,
                         data_coverage: Coverage) -> ScenarioResult:
    plan = build_new_account_plan(obs, params)
    return evaluate_plan(plan, cost_params, data_coverage, _extra(plan, reserve_summary(obs, params), params, cost_params))
