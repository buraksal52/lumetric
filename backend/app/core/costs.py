"""Cost components for a scenario plan (MODEL-02).

estimated cost = non-recoverable fees + other non-recoverable expenditure + opportunity cost of locked
capital + external-service / account-acquisition cost.

Units: every component is reported in XLM stroops (cost unit "XLM", 1 XLM = 10**7 stroops) because Stellar fees
are paid in XLM. Locked capital in an issued asset is converted with an explicit, caller-supplied rate that is
recorded with its origin; a user-entered rate is never presented as a verified market price. Principal that is
returned (floats) is not an expense; only its opportunity cost is. Rounding: each component is computed exactly
in Decimal and rounded once, half-up, to a whole stroop; the total is the sum of the rounded components.
Missing critical inputs leave the component (and total) as ``None`` - never zero.
"""
from __future__ import annotations

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from app.core.scenarios.controlled_target import Basis, ScenarioPlan
from app.schemas.analysis import AssetType

COST_UNIT = "XLM"
ROUNDING = "ROUND_HALF_UP to 1 stroop, once per component"
DAYS_PER_YEAR = Decimal(365)


class RateOrigin(str, Enum):
    MANUAL = "manual"          # entered by the user; not a verified market price
    MARKET_SOURCE = "market_source"


class ConversionRate(BaseModel):
    """XLM per 1 unit of the scenario asset."""
    model_config = ConfigDict(frozen=True)

    xlm_per_asset_unit: Decimal = Field(gt=0)
    origin: RateOrigin
    source: str | None = None
    as_of: datetime | None = None


class CostParameters(BaseModel):
    model_config = ConfigDict(frozen=True)

    base_fee_stroops_per_operation: int | None = Field(default=None, ge=0)
    annual_opportunity_rate: Decimal | None = Field(default=None, ge=0, description="e.g. 0.05 = 5% per year")
    other_nonrecoverable_stroops: int | None = Field(default=None, ge=0)
    external_service_stroops: int | None = Field(default=None, ge=0)
    account_acquisition_stroops_per_account: int | None = Field(
        default=None, ge=0, description="MODEL-08: price of obtaining one payer account; multiplied by the payer accounts the plan must control")
    conversion: ConversionRate | None = None


class CostComponent(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    amount_stroops: int | None
    unit: str = COST_UNIT
    formula: str
    inputs: dict[str, str]
    intermediate: dict[str, str]
    basis: Basis
    missing: tuple[str, ...] = ()
    note: str | None = None


class ExtraCosts(BaseModel):
    """Scenario-specific components (reserves, unrecovered transfers) added to the shared ones."""
    model_config = ConfigDict(frozen=True)

    components: tuple[CostComponent, ...] = ()
    missing_critical: tuple[str, ...] = ()
    assumed_zero: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


class CostBreakdown(BaseModel):
    model_config = ConfigDict(frozen=True)

    unit: str = COST_UNIT
    rounding: str = ROUNDING
    components: tuple[CostComponent, ...]
    total_stroops: int | None
    missing_critical: tuple[str, ...]
    assumed_zero: tuple[str, ...]
    warnings: tuple[str, ...]


def _round(d: Decimal) -> int:
    return int(d.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def compute_costs(plan: ScenarioPlan, cp: CostParameters, extra: ExtraCosts | None = None) -> CostBreakdown:
    missing_critical: list[str] = []
    assumed_zero: list[str] = []
    warnings: list[str] = []

    # 1. Non-recoverable fees: operations x per-operation fee (principal moves are not fees).
    ops = plan.total_operations
    if cp.base_fee_stroops_per_operation is None:
        fees = CostComponent(name="transaction_fees", amount_stroops=None, basis=Basis.PARAMETER,
                             formula="total_operations x base_fee_stroops_per_operation",
                             inputs={"total_operations": str(ops)}, intermediate={},
                             missing=("base_fee_stroops_per_operation",))
        missing_critical.append("base_fee_stroops_per_operation")
    else:
        fee_total = ops * cp.base_fee_stroops_per_operation
        fees = CostComponent(name="transaction_fees", amount_stroops=fee_total, basis=Basis.PARAMETER,
                             formula="total_operations x base_fee_stroops_per_operation",
                             inputs={"total_operations": str(ops), "base_fee_stroops_per_operation": str(cp.base_fee_stroops_per_operation)},
                             intermediate={"exact": str(fee_total)},
                             note="Inclusion fee only; surge pricing, Soroban resource fees and failed attempts are not modeled.")

    # 2. Other non-recoverable expenditure and 4. external service: unknown -> zero assumption, disclosed.
    def optional(name: str, value: int | None, label: str) -> CostComponent:
        if value is None:
            assumed_zero.append(name)
            return CostComponent(name=name, amount_stroops=0, basis=Basis.ASSUMED, formula=label,
                                 inputs={}, intermediate={},
                                 note="Not provided: zero is a disclosed assumption and does not mean the real cost is zero.")
        return CostComponent(name=name, amount_stroops=value, basis=Basis.PARAMETER, formula=label,
                             inputs={name: str(value)}, intermediate={})
    other = optional("other_nonrecoverable", cp.other_nonrecoverable_stroops, "user-supplied amount")
    # MODEL-08: external services = the lump sum you state + (payer accounts the plan must control) x (price per account).
    accounts = plan.observations.unique_payers
    per_account = cp.account_acquisition_stroops_per_account
    if per_account is None:
        assumed_zero.append("account_acquisition")
        external = optional("external_service", cp.external_service_stroops, "user-supplied amount")
    else:
        lump = cp.external_service_stroops
        acquisition = per_account * accounts
        if lump is None:
            assumed_zero.append("external_service")
        if per_account == 0:
            warnings.append("Account acquisition cost is zero as stated: obtaining payer accounts is not free in every setting, so real costs may be higher.")
        external = CostComponent(
            name="external_service", amount_stroops=(lump or 0) + acquisition, basis=Basis.PARAMETER,
            formula="user-supplied amount + payer_accounts x account_acquisition_stroops_per_account",
            inputs={"external_service_stroops": str(lump), "payer_accounts": str(accounts),
                    "account_acquisition_stroops_per_account": str(per_account)},
            intermediate={"account_acquisition_stroops": str(acquisition), "lump_sum_stroops": str(lump or 0)},
            note=("The lump sum was not provided: zero is a disclosed assumption for that part. " if lump is None else "")
                 + "The price per account is an input you stated, not market data.")

    # 3. Opportunity cost of locked capital = locked x annual rate x days / 365 (then converted to XLM).
    locked = plan.locked_capital_stroops
    days = plan.parameters.lock_days
    miss: list[str] = []
    if locked > 0:
        if cp.annual_opportunity_rate is None:
            miss.append("annual_opportunity_rate")
        if days is None:
            miss.append("lock_days")
        if plan.observations.asset.type is not AssetType.NATIVE and cp.conversion is None:
            miss.append("conversion")
    inputs = {"locked_capital_stroops": str(locked), "asset": plan.observations.asset.key,
              "annual_opportunity_rate": str(cp.annual_opportunity_rate), "lock_days": str(days)}
    formula = "locked_capital x annual_rate x lock_days / 365 [x xlm_per_asset_unit if asset is not native]"
    if miss:
        opp = CostComponent(name="capital_opportunity_cost", amount_stroops=None, basis=Basis.PARAMETER, formula=formula,
                            inputs=inputs, intermediate={}, missing=tuple(miss))
        missing_critical.extend(miss)
    else:
        exact = Decimal(0)
        inter: dict[str, str] = {}
        if locked > 0:
            exact = Decimal(locked) * cp.annual_opportunity_rate * days / DAYS_PER_YEAR
            inter["in_asset_stroops_exact"] = str(exact)
            if plan.observations.asset.type is not AssetType.NATIVE:
                exact *= cp.conversion.xlm_per_asset_unit
                inter["conversion"] = (f"{cp.conversion.xlm_per_asset_unit} XLM per unit, origin={cp.conversion.origin.value}, "
                                       f"source={cp.conversion.source}, as_of={cp.conversion.as_of.isoformat() if cp.conversion.as_of else None}")
                if cp.conversion.origin is RateOrigin.MANUAL:
                    warnings.append("Conversion rate was entered manually; it is not a verified market price.")
                if cp.conversion.as_of is None:
                    warnings.append("Conversion rate has no timestamp.")
        inter["xlm_stroops_exact"] = str(exact)
        opp = CostComponent(name="capital_opportunity_cost", amount_stroops=_round(exact), basis=Basis.ASSUMED, formula=formula,
                            inputs=inputs, intermediate=inter,
                            note="Cost of locking recoverable principal; the principal itself is not counted as an expense.")

    comps = (fees, other, opp, external)
    if extra is not None:
        comps = (*comps, *extra.components)
        missing_critical.extend(extra.missing_critical)
        assumed_zero.extend(extra.assumed_zero)
        warnings.extend(extra.warnings)
    total = None if missing_critical else sum(c.amount_stroops for c in comps if c.amount_stroops is not None)
    if assumed_zero:
        warnings.append("Zero assumed for: " + ", ".join(assumed_zero) + ". Real costs may be higher.")
    warnings.append("Estimate for one defined plan under stated assumptions; not a proven minimum.")
    return CostBreakdown(components=comps, total_stroops=total, missing_critical=tuple(dict.fromkeys(missing_critical)),
                         assumed_zero=tuple(assumed_zero), warnings=tuple(warnings))
