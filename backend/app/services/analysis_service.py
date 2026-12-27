"""Runs one analysis: collect -> analyze -> scenario. Status always reflects what actually happened."""
from __future__ import annotations

from typing import Callable

from app.core.activity import compute_activity
from app.core.collector import collect_payments
from app.core.relationships import build_relationships
from app.core.scenarios.controlled_target import Observations
from app.core.scenarios.result import ResultStatus, evaluate_scenario
from app.schemas.analysis import AnalysisRequest, Coverage, Period
from app.schemas.api import AnalysisCreate, AnalysisStatus
from app.storage.repository import Repository

HORIZON_BASE = {"testnet": "https://horizon-testnet.stellar.org", "public": "https://horizon.stellar.org"}
# fetch_factory(network) -> (fetch_json(url) -> dict, base_url)
FetchFactory = Callable[[str], tuple[Callable[[str], dict], str]]


def to_request(c: AnalysisCreate) -> AnalysisRequest:
    return AnalysisRequest(network=c.network, target=c.target, asset=c.asset, period=Period(start=c.start, end=c.end))


def run_analysis(analysis_id: str, create: AnalysisCreate, repo: Repository, fetch_factory: FetchFactory) -> None:
    try:
        req = to_request(create)
        fetch, base_url = fetch_factory(req.network.value)
        repo.set_status(analysis_id, AnalysisStatus.COLLECTING)
        first_url = f"{base_url}/accounts/{req.target}/payments?order=desc&limit=200"
        col = collect_payments(req, first_url, fetch, source=base_url)
        if col.quality.coverage is Coverage.FAILED:
            repo.set_result(analysis_id, {"quality": col.quality.model_dump(mode="json")})
            repo.set_status(analysis_id, AnalysisStatus.FAILED, "; ".join(col.quality.partial_reasons))
            return

        repo.set_status(analysis_id, AnalysisStatus.ANALYZING)
        activity = compute_activity(col.payments, req.period, req.asset, req.target)
        rel = build_relationships(col.payments, req.target, fetch, base_url)
        obs = Observations.from_activity(activity)
        scenario = evaluate_scenario(obs, create.scenario, create.costs, col.quality.coverage)

        reasons = list(col.quality.partial_reasons)
        if scenario.status is ResultStatus.MISSING_INPUTS:
            reasons.append("scenario inputs missing: " + ", ".join(scenario.missing_inputs))
        if rel.edges_truncated or rel.funder_lookups_skipped or rel.transactions_not_looked_up:
            reasons.append("relationship data truncated or not fully looked up")
        result = {
            "observations": {"activity": activity.model_dump(mode="json"),
                             "excluded": col.excluded, "duplicates_dropped": col.duplicates_dropped},
            "data_quality": col.quality.model_dump(mode="json"),
            "relationships": rel.model_dump(mode="json"),
            "scenario": scenario.model_dump(mode="json"),
            "incomplete_reasons": reasons,
        }
        repo.set_result(analysis_id, result)
        # complete only when data coverage is complete AND the scenario could be fully estimated.
        done = col.quality.coverage is Coverage.COMPLETE and scenario.status is ResultStatus.COMPLETE
        repo.set_status(analysis_id, AnalysisStatus.COMPLETE if done else AnalysisStatus.PARTIAL,
                        None if done else "; ".join(reasons))
    except Exception as e:  # noqa: BLE001 - recorded, never reported as success
        repo.set_status(analysis_id, AnalysisStatus.FAILED, f"{type(e).__name__}: {e}")
