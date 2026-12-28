"""Plan comparison for a stored analysis (PLANCMP-02): same observation, caller-supplied parameters per engine."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from app.core.costs import CostParameters
from app.core.plan_comparison import evaluate_plans
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.new_account import NewAccountParameters
from app.core.scenarios.sponsored_fee import SponsorParameters
from app.core.scenarios.third_party_target import ThirdPartyParameters
from app.schemas.analysis import Asset, Coverage
from app.schemas.api import AnalysisRecord


class SponsoredInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sponsor_access: bool | None = None
    scenario: ScenarioParameters | None = None   # defaults to the analysis' own scenario parameters


class PlanComparisonBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    costs: CostParameters | None = None          # defaults to the analysis' own cost parameters
    controlled: ScenarioParameters | None = None  # defaults to the analysis' own scenario parameters
    sponsored: SponsoredInput | None = None
    new_account: NewAccountParameters | None = None
    third_party: ThirdPartyParameters | None = None


class ComparisonError(ValueError):
    pass


def run_plan_comparison(rec: AnalysisRecord, body: PlanComparisonBody) -> dict:
    res = rec.result or {}
    activity = (res.get("observations") or {}).get("activity")
    quality = res.get("data_quality")
    if not activity or not quality:
        raise ComparisonError("analysis has no observations to evaluate")
    coverage = Coverage(quality["coverage"])
    if coverage is Coverage.FAILED:
        raise ComparisonError("data collection failed; there is nothing to compare")
    obs = Observations(asset=Asset.model_validate(activity["asset"]), payment_count=activity["payment_count"],
                       unique_payers=activity["distinct_payers"], volume_stroops=activity["volume_stroops"])
    own_scenario = ScenarioParameters.model_validate(rec.request.get("scenario") or {})
    own_costs = CostParameters.model_validate(rec.request.get("costs") or {})
    costs = body.costs or own_costs
    controlled = body.controlled or own_scenario
    sponsored = None if body.sponsored is None else (body.sponsored.scenario or own_scenario,
                                                     SponsorParameters(sponsor_access=body.sponsored.sponsor_access))
    out = evaluate_plans(obs, coverage, costs, controlled=controlled, sponsored=sponsored,
                         new_account=body.new_account, third_party=body.third_party)
    out["analysis_id"] = rec.id
    out["observation_source"] = "stored observations of this analysis (observed); every plan below is hypothetical"
    return out
