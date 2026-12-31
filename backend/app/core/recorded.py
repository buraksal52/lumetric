"""Recorded demo data (HACK-07): load a stored analysis and its original evidence file without any network access.

The original evidence file is kept exactly as recorded, with its original hash, and is stored untouched next to the analysis. The
analysis is stored as a NEW record (new id, new time) whose request label says it is recorded data. Everything the dashboard shows
for it is recomputed by the current code from the stored result, so the evidence the API serves for the imported record is a
separate, derived document with its own hash. The two hashes are expected to differ, and ``describe`` says why. The original hash
is never presented as valid for the derived content; it only says whether the original file still matches its own content.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.core.evidence import build_evidence, verify_evidence
from app.schemas.api import AnalysisRecord, AnalysisStatus

RECORDED_VERSION = "1.0"
KEY = "recorded_import"
PREFIX = "RECORDED DEMO DATA (loaded without network access)"


class RecordedError(ValueError):
    pass


def validate(analysis: dict[str, Any], evidence: dict[str, Any]) -> None:
    for k in ("request", "result", "status", "id"):
        if analysis.get(k) in (None, {}):
            raise RecordedError(f"the analysis file has no '{k}'")
    if analysis["status"] not in ("complete", "partial"):
        raise RecordedError(f"only a finished analysis can be loaded (status is {analysis['status']})")
    if not verify_evidence(evidence):
        raise RecordedError("the evidence file does not match its own hash, so it is not loaded as a recording")
    if (evidence.get("analysis") or {}).get("id") != analysis["id"]:
        raise RecordedError("the evidence file belongs to a different analysis than the analysis file")
    inp, req = evidence.get("input") or {}, analysis["request"]
    if (inp.get("target"), inp.get("start"), inp.get("end")) != (req.get("target"), req.get("start"), req.get("end")):
        raise RecordedError("the evidence input (target, period) differs from the analysis request")


def prepare(analysis: dict[str, Any], evidence: dict[str, Any], source_name: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Returns (request, result) for the new record; the original evidence is stored whole inside the result's import block."""
    validate(analysis, evidence)
    req = dict(analysis["request"])
    old = req.get("label")
    req["label"] = f"{PREFIX}{': ' + old if old else ''}"
    result = dict(analysis["result"])
    result[KEY] = {
        "version": RECORDED_VERSION, "source_file": source_name, "loaded_at": datetime.now(timezone.utc).isoformat(),
        "original_analysis_id": analysis["id"], "original_created_at": analysis.get("created_at"), "original_status": analysis["status"],
        "original_evidence": evidence,
    }
    return req, result


def describe(rec: AnalysisRecord) -> dict[str, Any]:
    imp = (rec.result or {}).get(KEY)
    if not imp:
        return {"is_recorded": False}
    orig = imp["original_evidence"]
    derived = build_evidence(rec) if rec.status in (AnalysisStatus.COMPLETE, AnalysisStatus.PARTIAL) else None
    ohash = orig["integrity"]["hash"]
    dhash = derived["integrity"]["hash"] if derived else None
    reasons = ["The imported record has a new analysis id and creation time, and both are part of the evidence."]
    ov, dv = (orig.get("versions") or {}).get("evidence") or orig.get("evidence_version"), (derived or {}).get("versions", {}).get("evidence")
    if ov != dv:
        reasons.append(f"The original evidence has version {ov}; the derived one is built by version {dv} of the code, which adds and reads more fields.")
    return {
        "is_recorded": True, "version": RECORDED_VERSION, "source_file": imp["source_file"], "loaded_at": imp["loaded_at"],
        "original": {"analysis_id": imp["original_analysis_id"], "created_at": imp["original_created_at"], "evidence_version": ov, "hash": ohash,
                     "verified_now": verify_evidence(orig),
                     "note": "Stored exactly as recorded. The hash says only that this file still matches its own content."},
        "derived": {"analysis_id": rec.id, "evidence_version": dv, "hash": dhash,
                    "note": "Computed now from the stored result by the current code. It is a different document, labelled as derived."},
        "hashes_equal": ohash == dhash,
        "why_different": reasons,
        "statement": ("Two evidence documents exist. The original is the recording and keeps its original hash. The derived one is what this "
                      "dashboard recomputes from the stored result; its hash is not the original hash, and the original hash is not valid for the derived content."),
    }
