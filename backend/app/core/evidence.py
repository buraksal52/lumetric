"""Evidence JSON for a finished analysis (REPORT-01).

Pure function of the stored analysis record: no clock, no network, so the same record always yields the same
document and hash. Canonical serialization: UTF-8 JSON, object keys sorted, separators (",", ":"), no insignificant
whitespace, ensure_ascii=False, NaN/Infinity forbidden, and no floats (money is integer stroops, Decimals are strings).
The hash is SHA-256 over the canonical bytes of the document WITHOUT its ``integrity`` block. It detects changes to
the file; it does not show that the data are true or complete, and replay needs the raw source records.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from app.core.validation import build_validation
from app.core.confidence import CONFIDENCE_VERSION, derive_confidence
from app.core.findings import FINDINGS_VERSION, generate_findings
from app.core.glossary import GLOSSARY_VERSION, build_glossary
from app.core.player import build_player
from app.core.trace import build_trace
from app.core.scenarios.controlled_target import SCENARIO_NAME, SCENARIO_VERSION
from app.schemas.api import AnalysisRecord, AnalysisStatus, TERMINAL

EVIDENCE_VERSION = "1.5"
HASH_ALGORITHM = "sha256"
CANONICALIZATION = ("UTF-8 JSON; keys sorted; separators ',' and ':'; ensure_ascii=false; no NaN/Infinity; no floats; "
                    "hash computed over the document without the 'integrity' block")


class EvidenceError(Exception):
    pass


def _reject_floats(o: Any, path: str = "$") -> None:
    if isinstance(o, float):
        raise EvidenceError(f"float at {path}: money and measurements must be integers or strings")
    if isinstance(o, dict):
        for k, v in o.items():
            _reject_floats(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            _reject_floats(v, f"{path}[{i}]")


def canonical_bytes(doc: dict[str, Any]) -> bytes:
    _reject_floats(doc)
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def compute_hash(doc: dict[str, Any]) -> str:
    body = {k: v for k, v in doc.items() if k != "integrity"}
    return hashlib.sha256(canonical_bytes(body)).hexdigest()


def verify_evidence(doc: dict[str, Any]) -> bool:
    """True if the stored hash matches the content. Says nothing about correctness of the content."""
    integ = doc.get("integrity") or {}
    return integ.get("algorithm") == HASH_ALGORITHM and integ.get("hash") == compute_hash(doc)


def build_evidence(rec: AnalysisRecord) -> dict[str, Any]:
    if rec.status not in TERMINAL:
        raise EvidenceError(f"analysis is {rec.status.value}; evidence exists only for finished analyses")
    res = rec.result or {}
    quality = res.get("data_quality")
    obs = res.get("observations")
    rel = res.get("relationships")
    scenario = res.get("scenario")
    base = (res.get("source") or {}).get("base_url")

    cov = res.get("coverage_report")
    ledger_status = ((cov or {}).get("ledger_range") or {}).get("status")
    unknown = []
    if ledger_status != "from_looked_up_transactions":
        unknown.append("ledger_range (payment records carry no ledger number; " +
                       ("only partly known from looked-up transactions)" if ledger_status else "not captured)"))
    if quality:
        unknown += list(quality.get("unknown_fields", []))
    operations = (obs or {}).get("operations", [])
    for op in operations:
        if base and not op.get("source_url"):
            op["source_url"] = f"{base}/operations/{op['operation_id']}"
    tx_refs = sorted({o["transaction_hash"] for o in operations})

    doc: dict[str, Any] = {
        "evidence_version": EVIDENCE_VERSION,
        "analysis": {"id": rec.id, "status": rec.status.value, "error": rec.error, "created_at": rec.created_at.isoformat()},
        "input": rec.request,
        "source": {**(res.get("source") or {}), "kind": "Horizon /accounts/{id}/payments",
                   "coverage": (quality or {}).get("coverage"), "pages_fetched": (quality or {}).get("pages_fetched"),
                   "records_seen": (quality or {}).get("records_seen"), "partial_reasons": (quality or {}).get("partial_reasons", []),
                   "unsupported": (quality or {}).get("unsupported", []),
                   "transaction_url_template": f"{base}/transactions/{{hash}}" if base else None},
        "observed": None if obs is None else {
            "measurements": obs["activity"], "excluded_counts": obs["excluded"], "duplicates_dropped": obs["duplicates_dropped"],
            "operation_ids": [o["operation_id"] for o in operations], "operations": operations,
            "transaction_hashes": tx_refs},
        "coverage_report": cov,
        "network_parameters": res.get("network_parameters"),
        "calculation_trace": build_trace(scenario, rel),
        "scenario_player": build_player(scenario),
        "plan_comparison": res.get("plan_comparison"),
        "decision_card": res.get("decision"),
        "key_findings": generate_findings(res, rec.request.get("target")),
        "confidence": derive_confidence(res),
        "testnet_validation": build_validation(res),
        "relationships": rel,
        "outgoing": res.get("outgoing"),
        "contract_transfers": res.get("contract_transfers"),
        "scenario": None if scenario is None else {
            "name": scenario["scenario"], "version": scenario["scenario_version"], "status": scenario["status"],
            "parameters": {"scenario": scenario["plan"]["parameters"], "costs": scenario["cost_parameters"]},
            "plan": {"steps": scenario["plan"]["steps"], "reproduced": scenario["plan"]["reproduced"],
                     "locked_capital_stroops": scenario["plan"]["locked_capital_stroops"],
                     "total_operations": scenario["plan"]["total_operations"], "feasibility": scenario["plan"]["feasibility"]},
            "assumptions": scenario["assumptions"],
            "intermediate_calculations": scenario["costs"]["components"],
            "rounding": scenario["costs"]["rounding"],
            "result": {"estimated_total_stroops": scenario["estimated_total_stroops"], "unit": scenario["unit"],
                       "missing_inputs": scenario["missing_inputs"], "feasibility_validated": scenario["feasibility_validated"],
                       "statement": scenario["statement"]},
            "conversion": scenario["cost_parameters"].get("conversion")},
        "glossary": build_glossary(),
        "unknown_fields": unknown,
        "incomplete_reasons": res.get("incomplete_reasons", []),
        "warnings": (scenario or {}).get("warnings", []),
        "limitations": [
            "Observations cover only classic payment operations collected from the named source within the stated coverage.",
            "Estimates are model results for one defined plan under stated assumptions, not a proven minimum, proof of fraud, or a safety guarantee.",
            "A hash detects file changes only; it does not prove correctness or completeness. Replay requires access to the source records.",
        ],
        "versions": {"evidence": EVIDENCE_VERSION, "glossary": GLOSSARY_VERSION, "findings": FINDINGS_VERSION, "confidence": CONFIDENCE_VERSION, "scenario": (scenario or {}).get("scenario_version", SCENARIO_VERSION),
                     "scenario_name": (scenario or {}).get("scenario", SCENARIO_NAME)},
    }
    doc["integrity"] = {"algorithm": HASH_ALGORITHM, "canonicalization": CANONICALIZATION, "hash": compute_hash(doc)}
    return doc
