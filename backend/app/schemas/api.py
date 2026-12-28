"""API request and record schemas."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import ScenarioParameters
from app.schemas.analysis import Asset, Network


class AnalysisStatus(str, Enum):
    QUEUED = "queued"
    COLLECTING = "collecting"
    ANALYZING = "analyzing"
    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"


TERMINAL = {AnalysisStatus.COMPLETE, AnalysisStatus.PARTIAL, AnalysisStatus.FAILED}


class AnalysisCreate(BaseModel):
    """POST /analyses body. Period is UTC [start, end); datetimes must carry a timezone."""
    model_config = ConfigDict(frozen=True)

    network: Network
    target: str
    start: datetime
    end: datetime
    asset: Asset
    scenario: ScenarioParameters = ScenarioParameters()
    costs: CostParameters = CostParameters()
    label: str | None = Field(default=None, max_length=160, description="free text shown with the report, e.g. 'synthetic demo data'")
    use_network_parameters: bool = False   # DATA-06: take the base fee (if not given) and record the base reserve from Horizon


class StatusEvent(BaseModel):
    status: AnalysisStatus
    at: datetime


class AnalysisRecord(BaseModel):
    id: str
    idempotency_key: str | None = None
    created_at: datetime
    updated_at: datetime
    status: AnalysisStatus
    error: str | None = None
    request: dict[str, Any]
    result: dict[str, Any] | None = None
    status_history: list[StatusEvent] = Field(default_factory=list)


class AnalysisSummary(BaseModel):
    """History list entry. Monetary values stay integer stroops; nothing is recomputed."""
    id: str
    created_at: datetime
    status: AnalysisStatus
    network: str
    target: str
    start: str
    end: str
    asset: str
    scenario: str | None = None
    scenario_version: str | None = None
    scenario_status: str | None = None
    estimated_total_stroops: int | None = None
    error: str | None = None


def summarize(rec: "AnalysisRecord") -> AnalysisSummary:
    req, res = rec.request, rec.result or {}
    sc = res.get("scenario") or {}
    a = req["asset"]
    asset = "native" if a["type"] == "native" else f"{a['code']}:{a['issuer']}"
    return AnalysisSummary(
        id=rec.id, created_at=rec.created_at, status=rec.status, network=req["network"], target=req["target"],
        start=req["start"], end=req["end"], asset=asset, scenario=sc.get("scenario"),
        scenario_version=sc.get("scenario_version"), scenario_status=sc.get("status"),
        estimated_total_stroops=sc.get("estimated_total_stroops"), error=rec.error)
