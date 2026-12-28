"""Testnet validation of the controlled-target plan (MODEL-09).

``feasibility_validated`` here is true only when an analysis's plan sits inside the conditions that were actually executed on
Testnet, and it lists the transaction references. It is a separate statement from the engine's own checklist (which stays
unverified): one recorded run does not show a minimum cost, does not cover other plans, and is not a Mainnet test.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

VALIDATION_VERSION = "1.0"
_RECORD = json.loads((Path(__file__).with_name("testnet_validation.json")).read_text())

TESTED_CONDITIONS = (
    "scenario controlled_target (one operation per transaction, each payment returned before the same payer's next one)",
    "native asset (no trustlines or issuer flags)",
    "base fee of 100 stroops per operation",
    "throwaway accounts far above the reserve",
)
NOT_COVERED = (
    "issued assets, trustlines, authorization flags, clawback",
    "other scenarios (sponsored fee, new account, third-party target) and fee-bump transactions",
    "fee surges, rate limits and throughput; Mainnet",
    "the network's own rejection of a transaction with more than 100 operations (only the SDK limit was seen)",
    "a minimum cost or any plan other than the one executed",
)


def build_validation(result: dict[str, Any]) -> dict[str, Any]:
    sc = result.get("scenario") or {}
    fee = (sc.get("cost_parameters") or {}).get("base_fee_stroops_per_operation")
    asset = ((result.get("observations") or {}).get("activity") or {}).get("asset") or {}
    native = asset.get("type", "native") == "native" if isinstance(asset, dict) else False
    reasons = []
    if sc.get("scenario") != "controlled_target": reasons.append("the scenario is not controlled_target")
    if not native: reasons.append("the asset is not native XLM")
    if fee != 100: reasons.append("the base fee is not the tested 100 stroops per operation" if fee is not None else "no base fee was given")
    if sc.get("status") != "complete": reasons.append("the scenario result is not complete")
    return {"version": VALIDATION_VERSION, "feasibility_validated": not reasons, "not_validated_because": reasons,
            "tested_conditions": list(TESTED_CONDITIONS), "not_covered": list(NOT_COVERED),
            "statement": ("The transaction structure of this plan was executed on Stellar Testnet under the tested conditions with the fees and operation "
                          "counts the model expected. One run; not a minimum, not other plans, not Mainnet."),
            "run": _RECORD}
