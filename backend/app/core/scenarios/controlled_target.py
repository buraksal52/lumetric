"""Controlled-target scenario contract (MODEL-01).

One *defined* plan, not a proven minimum and not a validated attack. It assumes the actor controls the
paying accounts and the target (so funds can be returned). It reproduces three aggregate observations:
payment_count, unique_payers (addresses) and volume - not the historical timestamps, daily shape or payer
identities. Observations come from the activity engine; everything else here is an assumption or parameter.
No costs are computed here (MODEL-02).
"""
from __future__ import annotations

from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.core.activity import ActivityMetrics
from app.schemas.analysis import Asset, AssetType

SCENARIO_NAME = "controlled_target"
SCENARIO_VERSION = "0.1.0"


class StepKind(str, Enum):
    TRUSTLINE_SETUP = "trustline_setup"
    FUNDING = "funding"
    PAYMENT = "payment"
    RETURN = "return"
    CONSOLIDATION = "consolidation"
    CREATE_ACCOUNT = "create_account"
    TRUSTLINE_REMOVAL = "trustline_removal"
    ACCOUNT_MERGE = "account_merge"


class Basis(str, Enum):
    OBSERVED = "observed"
    ASSUMED = "assumed"
    PARAMETER = "parameter"
    PROTOCOL_UNVERIFIED = "protocol_unverified"


class ScenarioParameters(BaseModel):
    """Plan parameters. ``None`` means not provided; it is never defaulted silently."""
    model_config = ConfigDict(frozen=True)

    payers_needing_trustline: int | None = Field(default=None, ge=0, description="issued assets only")
    lock_days: Decimal | None = Field(default=None, gt=0, description="days the floats stay locked before recovery")
    consolidate_at_end: bool = True


class Observations(BaseModel):
    """Copied from the activity engine; the only observed inputs the plan uses."""
    model_config = ConfigDict(frozen=True)

    asset: Asset
    payment_count: int = Field(ge=0)
    unique_payers: int = Field(ge=0)
    volume_stroops: int = Field(ge=0)

    @classmethod
    def from_activity(cls, m: ActivityMetrics) -> "Observations":
        return cls(asset=m.asset, payment_count=m.payment_count, unique_payers=m.distinct_payers,
                   volume_stroops=m.volume_stroops)


class PlanStep(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: StepKind
    description: str
    operation_count: int = Field(ge=0)
    amount_stroops: int | None = Field(default=None, description="total amount moved by this step, in the scenario asset")
    basis: Basis = Basis.ASSUMED


class Assumption(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    statement: str
    basis: Basis


class FeasibilityItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    item: str
    status: str  # "unverified" | "assumed" | "not_applicable"
    note: str


class ReproducedMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)

    payment_count: int
    unique_payers: int
    volume_stroops: int


class ScenarioPlan(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str = SCENARIO_NAME
    version: str = SCENARIO_VERSION
    observations: Observations
    parameters: ScenarioParameters
    assumptions: tuple[Assumption, ...]
    steps: tuple[PlanStep, ...]
    reproduced: ReproducedMetrics
    locked_capital_stroops: int = Field(description="sum of floats held by payers at once, before payments (recoverable principal, not an expense)")
    total_operations: int
    missing_parameters: tuple[str, ...]
    feasibility: tuple[FeasibilityItem, ...]
    limitations: tuple[str, ...]


def payment_amounts(payment_count: int, volume_stroops: int) -> list[int]:
    """Deterministic split: volume // count each, the remainder as +1 stroop on the first payments."""
    if payment_count == 0:
        return []
    base, rem = divmod(volume_stroops, payment_count)
    if base < 1:
        raise ValueError("volume must be at least 1 stroop per payment")
    return [base + 1] * rem + [base] * (payment_count - rem)


def build_plan(obs: Observations, params: ScenarioParameters) -> ScenarioPlan:
    p, n, v = obs.payment_count, obs.unique_payers, obs.volume_stroops
    if p == 0:
        if n or v:
            raise ValueError("no payments but non-zero payers or volume")
    elif not 1 <= n <= p:
        raise ValueError("unique payers must be between 1 and payment count")
    amounts = payment_amounts(p, v)
    # payment i is made by payer i % n; each payer is funded with its own largest payment (returns recycle it).
    floats = [max(amounts[j::n]) for j in range(n)] if p else []
    locked = sum(floats)
    issued = obs.asset.type is not AssetType.NATIVE

    missing = []
    if issued and params.payers_needing_trustline is None:
        missing.append("payers_needing_trustline")
    if params.lock_days is None:
        missing.append("lock_days")

    steps: list[PlanStep] = []
    if issued and params.payers_needing_trustline:
        steps.append(PlanStep(kind=StepKind.TRUSTLINE_SETUP, operation_count=params.payers_needing_trustline,
                              description="Payers without a trustline to the asset add one (change_trust)",
                              basis=Basis.PARAMETER))
    if p:
        steps.append(PlanStep(kind=StepKind.FUNDING, operation_count=n, amount_stroops=locked,
                              description="Actor's funder account sends each payer a float equal to that payer's largest payment"))
        steps.append(PlanStep(kind=StepKind.PAYMENT, operation_count=p, amount_stroops=v,
                              description="Payments payer -> target in the same asset; counts and total match the observation"))
        steps.append(PlanStep(kind=StepKind.RETURN, operation_count=p, amount_stroops=v,
                              description="Controlled target sends each payment amount back to its payer (not an observed event)"))
        if params.consolidate_at_end:
            steps.append(PlanStep(kind=StepKind.CONSOLIDATION, operation_count=n, amount_stroops=locked,
                                  description="Payers return the floats to the funder account"))

    assumptions = (
        Assumption(name="controls_target", basis=Basis.ASSUMED,
                   statement="The actor controls the target, or the return of funds from it; this is not observed."),
        Assumption(name="controls_payers", basis=Basis.ASSUMED,
                   statement="The actor already controls the payer accounts; account creation and reserves are out of scope (new-account scenario, later)."),
        Assumption(name="payers_hold_fee_xlm", basis=Basis.ASSUMED,
                   statement="Payers and target hold enough native balance for fees and reserves; not costed or checked here."),
        Assumption(name="payment_amounts", basis=Basis.ASSUMED,
                   statement="Volume is split evenly (remainder as +1 stroop on first payments); the historical amount distribution is not reproduced."),
        Assumption(name="immediate_return", basis=Basis.ASSUMED,
                   statement="Each payment is returned before the payer's next one, so a payer's float equals its largest payment."),
        Assumption(name="funds_return_possible", basis=Basis.ASSUMED,
                   statement="Funds sent to the target can be returned in the same asset (e.g. no clawback, authorization or trustline limit blocks it)."),
    )
    feasibility = (
        FeasibilityItem(item="Operation count and fees per step under real Stellar rules", status="unverified",
                        note="Fees are charged per operation; batching, multi-source signing and the 100-operation transaction limit are not modeled."),
        FeasibilityItem(item="Issued asset allows the plan (trustlines, authorization flags, clawback, limits)", status="not_applicable" if not issued else "unverified",
                        note="Native asset needs no trustline." if not issued else "Asset flags and trustline limits of the issuer were not inspected."),
        FeasibilityItem(item="Rate limits and ledger throughput for the number of operations", status="unverified",
                        note="Testnet throughput and Horizon/RPC rate limits have not been measured."),
        FeasibilityItem(item="Payer and target account availability and reserves", status="assumed",
                        note="Assumed controlled and funded; see assumptions."),
        FeasibilityItem(item="Plan executed on Testnet", status="unverified",
                        note="This plan was not executed. One separate small native-asset example (docs/EXPERIMENT.md) ran on Testnet with fees equal to the expected value; that does not validate this plan or prove a minimum."),
    )
    limitations = (
        "This is one defined plan; the cost of other plans may be lower or higher. It is not a proven global minimum.",
        "Aggregate metrics are matched; historical addresses, timing, daily shape and amount distribution are not.",
        "A reproduced metric does not mean the target performed this plan or that its activity was fake.",
    )
    total_ops = sum(s.operation_count for s in steps)
    return ScenarioPlan(
        observations=obs, parameters=params, assumptions=assumptions, steps=tuple(steps),
        reproduced=ReproducedMetrics(payment_count=p, unique_payers=n, volume_stroops=v),
        locked_capital_stroops=locked, total_operations=total_ops, missing_parameters=tuple(missing),
        feasibility=feasibility, limitations=limitations)
