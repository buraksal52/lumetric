"""Runs one analysis: collect -> analyze -> scenario. Status always reflects what actually happened."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from app.core.activity import compute_activity
from app.core.collector import collect_payments
from app.core.contract_transfers import build_contract_transfers
from app.core.outgoing import build_outgoing
from app.core.coverage import build_coverage_report
from app.core.relationships import build_relationships
from app.core.scenarios.controlled_target import Observations
from app.core.scenarios.result import ResultStatus, evaluate_scenario
from app.schemas.analysis import AnalysisRequest, Coverage, Period
from app.schemas.api import AnalysisCreate, AnalysisStatus
from app.stellar.network_params import NetworkParametersError, fetch_network_parameters
from app.storage.repository import Repository

HORIZON_BASE = {"testnet": "https://horizon-testnet.stellar.org", "public": "https://horizon.stellar.org"}
# fetch_factory(network) -> (fetch_json(url) -> dict, base_url)
FetchFactory = Callable[[str], tuple[Callable[[str], dict], str]]


def to_request(c: AnalysisCreate) -> AnalysisRequest:
    return AnalysisRequest(network=c.network, target=c.target, asset=c.asset, period=Period(start=c.start, end=c.end))


def _network_parameters(create: AnalysisCreate, fetch, base_url: str):
    """DATA-06: returns (cost parameters to use, provenance record). A value you gave is manual and wins; a fetched value is
    recorded with its source and time; a failed fetch is recorded and the parameter stays not provided (never invented)."""
    given = create.costs.base_fee_stroops_per_operation
    rec: dict = {"requested": create.use_network_parameters, "fetched": None, "error": None,
                 "base_fee_stroops_per_operation": {"value": given, "origin": "manual" if given is not None else "not_provided"},
                 "base_reserve_stroops": {"value": None, "origin": "not_fetched"}}
    if not create.use_network_parameters:
        return create.costs, rec
    try:
        fetched = fetch_network_parameters(fetch, base_url, datetime.now(timezone.utc))
    except NetworkParametersError as e:
        rec["error"] = str(e)
        return create.costs, rec
    rec["fetched"] = fetched
    rec["base_reserve_stroops"] = {"value": fetched["base_reserve_stroops"], "origin": "fetched"}
    if given is None:
        rec["base_fee_stroops_per_operation"] = {"value": fetched["base_fee_stroops"], "origin": "fetched"}
        return create.costs.model_copy(update={"base_fee_stroops_per_operation": fetched["base_fee_stroops"]}), rec
    rec["base_fee_stroops_per_operation"]["note"] = f"your value was used; the network's current base fee is {fetched['base_fee_stroops']}"
    return create.costs, rec


def run_analysis(analysis_id: str, create: AnalysisCreate, repo: Repository, fetch_factory: FetchFactory) -> None:
    try:
        req = to_request(create)
        fetch, base_url = fetch_factory(req.network.value)
        repo.set_status(analysis_id, AnalysisStatus.COLLECTING)
        first_url = f"{base_url}/accounts/{req.target}/payments?order=desc&limit=200"
        collected_at = datetime.now(timezone.utc).isoformat()
        col = collect_payments(req, first_url, fetch, source=base_url)
        if col.quality.coverage is Coverage.COMPLETE and req.period.end > datetime.fromisoformat(collected_at):
            # the walk is complete only for what existed at collection time; the rest of the period is unobservable
            col.quality = col.quality.model_copy(update={
                "coverage": Coverage.PARTIAL,
                "partial_reasons": (*col.quality.partial_reasons,
                                    f"requested period ends in the future ({req.period.end.isoformat()}); activity after collection time {collected_at} cannot be included")})
        if col.quality.coverage is Coverage.FAILED:
            repo.set_result(analysis_id, {"source": {"base_url": base_url, "collected_at": collected_at},
                                          "data_quality": col.quality.model_dump(mode="json"),
                                          "coverage_report": build_coverage_report(col.quality, None, {"base_url": base_url, "collected_at": collected_at})})
            repo.set_status(analysis_id, AnalysisStatus.FAILED, "; ".join(col.quality.partial_reasons))
            return

        repo.set_status(analysis_id, AnalysisStatus.ANALYZING)
        activity = compute_activity(col.payments, req.period, req.asset, req.target)
        rel = build_relationships(col.payments, req.target, fetch, base_url)
        outgoing = build_outgoing(col, req.target, activity.volume_stroops, col.quality.coverage)
        obs = Observations.from_activity(activity)
        costs, net_params = _network_parameters(create, fetch, base_url)
        scenario = evaluate_scenario(obs, create.scenario, costs, col.quality.coverage)

        reasons = list(col.quality.partial_reasons)
        if scenario.status is ResultStatus.MISSING_INPUTS:
            reasons.append("scenario inputs missing: " + ", ".join(scenario.missing_inputs))
        if rel.edges_truncated or rel.funder_lookups_skipped or rel.transactions_not_looked_up:
            reasons.append("relationship data truncated or not fully looked up")
        if net_params["error"]:
            reasons.append("network parameters could not be fetched: " + net_params["error"])
        result = {
            "source": {"base_url": base_url, "collected_at": collected_at},
            "observations": {"activity": activity.model_dump(mode="json"),
                             "excluded": col.excluded, "duplicates_dropped": col.duplicates_dropped,
                             "operations": [{"operation_id": p.operation_id, "transaction_hash": p.transaction_hash,
                                             "created_at": p.created_at.isoformat(), "payer": p.payer,
                                             "amount_stroops": p.amount_stroops, "source_url": p.source_url}
                                            for p in col.payments]},
            "data_quality": col.quality.model_dump(mode="json"),
            "coverage_report": build_coverage_report(col.quality, rel, {"base_url": base_url, "collected_at": collected_at}, outgoing),
            "relationships": rel.model_dump(mode="json"),
            "outgoing": outgoing,
            "contract_transfers": build_contract_transfers(col, req.target, col.quality.coverage),
            "scenario": scenario.model_dump(mode="json"),
            "network_parameters": net_params,
            "incomplete_reasons": reasons,
        }
        repo.set_result(analysis_id, result)
        # complete only when data coverage is complete AND the scenario could be fully estimated.
        done = col.quality.coverage is Coverage.COMPLETE and scenario.status is ResultStatus.COMPLETE
        repo.set_status(analysis_id, AnalysisStatus.COMPLETE if done else AnalysisStatus.PARTIAL,
                        None if done else "; ".join(reasons))
    except Exception as e:  # noqa: BLE001 - recorded, never reported as success
        repo.set_status(analysis_id, AnalysisStatus.FAILED, f"{type(e).__name__}: {e}")
