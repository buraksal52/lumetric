from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request, Response

from app.schemas.api import AnalysisCreate, AnalysisRecord
from app.services.analysis_service import run_analysis, to_request

router = APIRouter(prefix="/analyses", tags=["analyses"])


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


@router.get("/{analysis_id}", response_model=AnalysisRecord)
def get_analysis(analysis_id: str, request: Request):
    rec = request.app.state.repo.get(analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    return rec
