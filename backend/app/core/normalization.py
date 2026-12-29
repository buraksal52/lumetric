"""Imitation-cost normalization (NORM-01).

The estimated cost of the one modeled plan, divided by the observed volume and by the number of payer addresses, so that
targets of different size can be compared. Pure function of a stored result: no new data, no conversion. Per-volume cost
is shown only for XLM volume (an issued asset would need a conversion rate, which is an assumption, so it is "not
determinable"). A value is never shown when the estimate, the volume or the payer count is missing or zero.
Exact integer / Decimal arithmetic; stroops, round half up. It is the cost of one plan under stated assumptions, not a proven minimum.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

NORMALIZATION_VERSION = "1.0"
STROOPS_PER_XLM = 10_000_000
LIMITS = [
    "The estimate is the modeled cost of one defined plan under stated assumptions; it is not a proven minimum.",
    "These values describe the plan, not the target's behavior, and are not a fraud verdict.",
]


def _item(item_id: str, label: str, unit: str, value: str | None, reason: str | None) -> dict[str, Any]:
    return {"id": item_id, "label": label, "unit": unit, "value": value, "status": "ok" if value is not None else "not_determinable", "reason": reason}


def build_normalization(result: dict[str, Any] | None) -> dict[str, Any]:
    res = result or {}
    sc = res.get("scenario") or {}
    est = sc.get("estimated_total_stroops")
    act = (res.get("observations") or {}).get("activity") or {}
    vol, payers = act.get("volume_stroops"), act.get("distinct_payers")
    native = (act.get("asset") or {}).get("type") == "native"
    note = None if sc.get("status") in (None, "complete") else f"The scenario result is {sc.get('status')}, not complete."

    if not isinstance(est, int):
        why_est = "The estimate is missing."
        per_volume = per_payer = None
        reasons = (why_est, why_est)
    else:
        reasons = (None, None)
        per_volume = per_payer = None
        if not native:
            reasons = ("The volume is not in XLM, and converting it would need an assumed rate.", None)
        elif not isinstance(vol, int) or vol <= 0:
            reasons = ("The observed volume is zero or unknown.", None)
        else:
            per_volume = format((Decimal(est) * STROOPS_PER_XLM / Decimal(vol)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")
        if not isinstance(payers, int) or payers <= 0:
            reasons = (reasons[0], "The number of payer addresses is zero or unknown.")
        else:
            per_payer = str((Decimal(est) / Decimal(payers)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return {"version": NORMALIZATION_VERSION, "estimate_stroops": est if isinstance(est, int) else None, "scenario_note": note,
            "items": [_item("cost_per_xlm_volume", "Estimated cost per 1 XLM of volume", "stroops", per_volume, reasons[0]),
                      _item("cost_per_payer_account", "Estimated cost per payer address", "stroops", per_payer, reasons[1])],
            "limits": LIMITS}
