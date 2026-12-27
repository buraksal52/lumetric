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
