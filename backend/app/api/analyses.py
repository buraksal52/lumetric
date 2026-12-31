from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query, Request, Response

from app.core.batch_comparison import build_batch_comparison
from app.core.comparison import compare_records
from app.core.recorded import KEY as RECORDED_KEY, RecordedError, describe as describe_recorded, prepare as prepare_recorded
from app.core.side_by_side import build_side_by_side
from app.core.confidence import derive_confidence
from app.core.validation import build_validation
from app.core.decision import DecisionError, build_decision
from app.core.findings import generate_findings
from app.core.flow import build_flow
from app.core.normalization import build_normalization
from app.core.signals import build_signals
from app.core.player import build_player
from app.core.questions import generate_questions
from app.core.scenarios.result import ScenarioResult
from app.core.montecarlo import DEFAULT_SAMPLES, MAX_SAMPLES, default_distributions, run_monte_carlo
from app.core.profiles import run_profiles
from app.core.sensitivity import SensitivityResult, run_sensitivity
from app.core.evidence import EvidenceError, build_evidence
from app.schemas.api import TERMINAL, AnalysisCreate, AnalysisStatus, AnalysisRecord, AnalysisSummary, summarize
from app.services.analysis_service import run_analysis, to_request
from app.services.plan_comparison_service import ComparisonError, PlanComparisonBody, run_plan_comparison

router = APIRouter(prefix="/analyses", tags=["analyses"])


class CompareBody(BaseModel):
    left_id: str
    right_id: str


@router.post("", status_code=202, response_model=AnalysisRecord)
def create_analysis(body: AnalysisCreate, background: BackgroundTasks, request: Request, response: Response,
                    idempotency_key: str | None = Header(default=None)):
    try:
        to_request(body)  # validates period ordering before anything is stored
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    repo = request.app.state.repo
    rec, created = repo.create(body.model_dump(mode="json"), idempotency_key)
    if created:
        background.add_task(run_analysis, rec.id, body, repo, request.app.state.fetch_factory)
    else:
        response.status_code = 200  # repeated request: existing analysis, nothing new started
    return rec


@router.get("", response_model=list[AnalysisSummary])
def list_analyses(request: Request, target: str | None = None, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    """History, newest first. Each entry is its own analysis; nothing is merged or recomputed."""
    return [summarize(r) for r in request.app.state.repo.list(target=target, limit=limit, offset=offset)]


@router.get("/{analysis_id}", response_model=AnalysisRecord)
def get_analysis(analysis_id: str, request: Request):
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    return rec


class ImportBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    analysis: dict
    evidence: dict
    source_file: str = Field(default="recorded demo", max_length=200)


@router.post("/import-recorded", status_code=201)
def import_recorded(body: ImportBody, request: Request):
    """HACK-07: load a recorded analysis and its original evidence file with no network access. See app/core/recorded.py."""
    try:
        req, result = prepare_recorded(body.analysis, body.evidence, body.source_file)
    except RecordedError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    repo = request.app.state.repo
    rec, _ = repo.create(req, None)
    repo.set_result(rec.id, result)
    repo.set_status(rec.id, AnalysisStatus(body.analysis["status"]))
    return {"id": rec.id, **describe_recorded(repo.get(rec.id))}


@router.get("/{analysis_id}/recorded")
def get_recorded(analysis_id: str, request: Request):
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    return {"analysis_id": rec.id, **describe_recorded(rec)}


@router.get("/{analysis_id}/recorded/original-evidence")
def get_recorded_original(analysis_id: str, request: Request):
    """The original evidence file of a loaded recording, exactly as recorded."""
    rec = request.app.state.repo.get(analysis_id)
    imp = ((rec.result or {}).get(RECORDED_KEY)) if rec else None
    if not imp:
        raise HTTPException(status_code=404, detail="no recorded evidence for this analysis")
    return imp["original_evidence"]


@router.get("/{analysis_id}/evidence")
def get_evidence(analysis_id: str, request: Request):
    """Versioned evidence JSON with canonical hash. 404 unknown analysis; 409 if not finished."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    try:
        return build_evidence(rec)
    except EvidenceError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.get("/{analysis_id}/questions")
def get_questions(analysis_id: str, request: Request):
    """Observation-based follow-up questions; neutral wording, generated only from known observations."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    return {"analysis_id": rec.id, "status": rec.status.value, "questions": generate_questions(rec.result)}


class SensitivityBody(BaseModel):
    changes: dict[str, Any]


@router.post("/{analysis_id}/sensitivity", response_model=SensitivityResult)
def sensitivity(analysis_id: str, body: SensitivityBody, request: Request):
    """Recalculate with changed parameters; nothing is stored and the original record is untouched."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    scenario = (rec.result or {}).get("scenario")
    if not scenario:
        raise HTTPException(status_code=409, detail="analysis has no scenario result to vary")
    try:
        return run_sensitivity(ScenarioResult.model_validate(scenario), body.changes)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


class BatchBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    analysis_ids: list[str] = Field(min_length=2, max_length=20)


@router.post("/batch-comparison")
def batch_comparison(body: BatchBody, request: Request):
    """REPORT-08: rank stored analyses (each with a decision card) by reward-to-estimate ratio, only within comparable groups."""
    repo = request.app.state.repo
    recs = []
    for aid in body.analysis_ids:
        rec = repo.get(aid)
        if rec is None:
            raise HTTPException(status_code=404, detail=f"analysis not found: {aid}")
        recs.append(rec)
    try:
        return build_batch_comparison(recs)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.post("/side-by-side")
def side_by_side(body: CompareBody, request: Request):
    """HACK-04: two stored analyses (usually different targets) side by side, under written comparability rules. The period comparison is unchanged."""
    repo = request.app.state.repo
    left, right = repo.get(body.left_id), repo.get(body.right_id)
    if left is None or right is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    return build_side_by_side(left, right)


@router.post("/compare")
def compare(body: CompareBody, request: Request):
    repo = request.app.state.repo
    left, right = repo.get(body.left_id), repo.get(body.right_id)
    if left is None or right is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    return compare_records(left, right)


@router.get("/{analysis_id}/plan")
def get_plan(analysis_id: str, request: Request):
    """The scenario plan as ordered, hypothetical steps (scenario player data)."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    player = build_player((rec.result or {}).get("scenario"))
    if player is None:
        raise HTTPException(status_code=409, detail="analysis has no scenario plan")
    return {"analysis_id": rec.id, "analysis_status": rec.status.value, **player}


@router.post("/{analysis_id}/plan-comparison")
def plan_comparison(analysis_id: str, body: PlanComparisonBody, request: Request):
    """Compare scenario plans on this analysis' observation and store the comparison so the evidence can include it."""
    repo = request.app.state.repo
    rec = repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    try:
        out = run_plan_comparison(rec, body)
    except ComparisonError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    repo.set_result(analysis_id, {**(rec.result or {}), "plan_comparison": out})
    return out


class PolicyBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    acceptable_ratio: Decimal | None = Field(default=None, gt=0, le=1000)
    caution_ratio: Decimal | None = Field(default=None, gt=0, le=1000)


class DecisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reward_amount: Decimal = Field(ge=0, max_digits=30, decimal_places=7)
    reward_unit: str = Field(default="XLM", max_length=12)
    xlm_per_unit: Decimal | None = Field(default=None, gt=0)
    policy: PolicyBody | None = None


@router.get("/{analysis_id}/profiles")
def get_profiles(analysis_id: str, request: Request):
    """MODEL-08: low / base / high example parameter sets evaluated through the sensitivity mechanism. Nothing is stored."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    scenario = (rec.result or {}).get("scenario")
    if scenario is None:
        raise HTTPException(status_code=409, detail="analysis has no scenario result")
    try:
        return {"analysis_id": rec.id, **run_profiles(ScenarioResult.model_validate(scenario))}
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


class MonteCarloBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: int = Field(default=0, ge=0, le=2**63 - 1)
    samples: int = Field(default=DEFAULT_SAMPLES, ge=1, le=MAX_SAMPLES)
    distributions: dict[str, dict[str, Any]] | None = None


@router.post("/{analysis_id}/monte-carlo")
def monte_carlo(analysis_id: str, body: MonteCarloBody, request: Request):
    """MODEL-10: cost range from seeded uniform parameter distributions (defaults span the low and high profiles). Nothing is stored."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    scenario = (rec.result or {}).get("scenario")
    if scenario is None:
        raise HTTPException(status_code=409, detail="analysis has no scenario result")
    try:
        return {"analysis_id": rec.id, **run_monte_carlo(ScenarioResult.model_validate(scenario), body.distributions, body.seed, body.samples)}
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.get("/{analysis_id}/monte-carlo/defaults")
def monte_carlo_defaults(analysis_id: str, request: Request):
    """The distributions used when none are supplied, so a client can show and edit them."""
    if request.app.state.repo.get(analysis_id) is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    return {"seed": 0, "samples": DEFAULT_SAMPLES, "max_samples": MAX_SAMPLES, "distributions": default_distributions()}


@router.post("/{analysis_id}/decision")
def decision_card(analysis_id: str, body: DecisionBody, request: Request):
    """REPORT-04: decision summary card for a reward the caller states, under an editable example policy. Stored so the evidence records it."""
    repo = request.app.state.repo
    rec = repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    if rec.status not in TERMINAL:
        raise HTTPException(status_code=409, detail=f"analysis is {rec.status.value}; a decision card needs a finished analysis")
    try:
        card = build_decision(rec.result, body.reward_amount, body.reward_unit, body.xlm_per_unit,
                              body.policy.model_dump(exclude_none=True) if body.policy else None)
    except DecisionError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    repo.set_result(analysis_id, {**(rec.result or {}), "decision": card})
    return card


@router.get("/{analysis_id}/confidence")
def get_confidence(analysis_id: str, request: Request):
    """REPORT-06: High / Medium / Low label for how well the estimate is supported, with the reasons that lowered it."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    if rec.status not in TERMINAL:
        raise HTTPException(status_code=409, detail=f"analysis is {rec.status.value}; confidence needs a finished analysis")
    return {"analysis_id": rec.id, **derive_confidence(rec.result)}


@router.get("/{analysis_id}/findings")
def get_findings(analysis_id: str, request: Request):
    """REPORT-05: neutral, rule-based key findings from known observations only."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    if rec.status not in TERMINAL:
        raise HTTPException(status_code=409, detail=f"analysis is {rec.status.value}; findings need a finished analysis")
    return {"analysis_id": rec.id, **generate_findings(rec.result, rec.request.get("target"))}


@router.get("/{analysis_id}/signals")
def get_signals(analysis_id: str, request: Request):
    """DATA-07: descriptive structural signals (supporting information only; no score, label or verdict)."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    if rec.status not in TERMINAL:
        raise HTTPException(status_code=409, detail=f"analysis is {rec.status.value}; signals need a finished analysis")
    return {"analysis_id": rec.id, **build_signals(rec.result, rec.request.get("target"))}


@router.get("/{analysis_id}/normalization")
def get_normalization(analysis_id: str, request: Request):
    """NORM-01: estimated cost per 1 XLM of volume and per payer address, from the stored estimate and observations."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    if rec.status not in TERMINAL:
        raise HTTPException(status_code=409, detail=f"analysis is {rec.status.value}; normalization needs a finished analysis")
    return {"analysis_id": rec.id, **build_normalization(rec.result)}


@router.get("/{analysis_id}/flow")
def get_flow(analysis_id: str, request: Request):
    """Observed payer->target edges with source links, and separately labeled assumed edges and steps."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    flow = build_flow(rec.result)
    if flow is None:
        raise HTTPException(status_code=409, detail="analysis has no relationship data")
    return {"analysis_id": rec.id, "analysis_status": rec.status.value, **flow}


@router.get("/{analysis_id}/validation")
def get_validation(analysis_id: str, request: Request):
    """MODEL-09: whether this plan sits inside the conditions executed on Testnet, with the transaction references."""
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    if rec.status not in TERMINAL or rec.result is None:
        raise HTTPException(status_code=409, detail=f"analysis is {rec.status.value}; validation needs a finished analysis")
    return {"analysis_id": rec.id, **build_validation(rec.result)}
