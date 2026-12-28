"""Structural signals (DATA-07): supporting information next to the key findings.

Four descriptive signals computed only from stored observations: payer clusters (payers with the same observed
creator), amount roundness, return loops, and time of day. A signal says whether a structural pattern is present in
what was collected; it never carries a score, a colour, a flag or a conclusion, and it never labels an address. The
thresholds that decide ``pattern_present`` are descriptive policy choices recorded in the output. A signal that cannot
be established from the collected data says so (``status: not_determinable``) instead of guessing; too few payments
give ``status: too_few_payments``. Exact integer / Decimal arithmetic; no floats.
"""
from __future__ import annotations

from collections import Counter
from decimal import Decimal
from typing import Any

SIGNALS_VERSION = "1.0"
MIN_PAYMENTS = 5
STROOPS_PER_UNIT = 10_000_000
THRESHOLDS = {"round_amount_share": "0.8", "busiest_hour_share": "0.5", "min_payments": str(MIN_PAYMENTS),
              "min_cluster_size": "2"}
THRESHOLD_NOTE = ("Descriptive thresholds for saying a pattern is present; they are policy choices, not scientific limits. "
                  "A present pattern is supporting information, not a conclusion about any account.")
LIMITS = [
    "Structural signals are supporting information, not a fraud verdict and not a label for any address.",
    "An address is not necessarily a person; a shared creator, round amounts or a busy hour have many ordinary explanations.",
    "Signals describe only the payments collected for this period, within the stated coverage.",
]


def _pct(part: int, whole: int) -> str:
    return f"{part * 100 // whole}%"


def _signal(sid: str, glossary: str | None, title: str) -> dict[str, Any]:
    return {"id": sid, "glossary": glossary, "title": title, "status": "ok", "pattern_present": False, "text": "", "values": {}, "evidence": []}


def build_signals(result: dict[str, Any] | None) -> dict[str, Any]:
    res = result or {}
    q = res.get("data_quality") or {}
    out: dict[str, Any] = {"version": SIGNALS_VERSION, "thresholds": {**THRESHOLDS, "note": THRESHOLD_NOTE}, "coverage": q.get("coverage"),
                           "coverage_note": None, "signals": [], "limits": LIMITS}
    if q and q.get("coverage") != "complete":
        out["coverage_note"] = (f"The data coverage is {q.get('coverage')} ({'; '.join(q.get('partial_reasons') or []) or 'no reason recorded'}). "
                                "These signals describe only what was collected.")
    obs = res.get("observations") or {}
    act = obs.get("activity") or {}
    ops = obs.get("operations") or []
    rel = res.get("relationships") or {}
    n = act.get("payment_count") or 0
    if not n:
        return out
    few = f"Only {n} payment(s) were counted; at least {MIN_PAYMENTS} are needed before a share or distribution is described."

    # 1. payer clusters: payers whose creator is the same OBSERVED account (unknown creators are not grouped)
    s = _signal("payer_clusters", "funder", "Payers with the same observed creator")
    s["evidence"] = ["relationships.funders", "relationships.funder_groups"]
    groups: dict[str, list[str]] = {}
    for f in rel.get("funders") or []:
        if f.get("status") == "observed" and f.get("funder"):
            groups.setdefault(f["funder"], []).append(f["account"])
    unknown = sum(1 for f in rel.get("funders") or [] if f.get("status") != "observed")
    big = {k: sorted(v) for k, v in groups.items() if len(v) >= int(THRESHOLDS["min_cluster_size"])}
    if not rel.get("funders"):
        s.update(status="not_determinable", text="No payer creators were looked up, so payer clusters cannot be described.")
    else:
        s["pattern_present"] = bool(big)
        s["values"] = {"clusters": [{"creator": k, "payer_addresses": v} for k, v in sorted(big.items())],
                       "payers_with_observed_creator": sum(len(v) for v in groups.values()), "payers_creator_unknown": unknown}
        s["text"] = (f"{len(big)} group(s) of payer addresses share the same observed creator account; creators of {unknown} payer address(es) could not be established."
                     if big else f"No two payer addresses with an established creator share one creator; creators of {unknown} payer address(es) could not be established.")
    out["signals"].append(s)

    # 2. amount roundness: amounts that are a whole number of units (1 unit = 10,000,000 stroops)
    s = _signal("amount_roundness", None, "Round payment amounts")
    s["evidence"] = ["observations.operations"]
    if not ops or len(ops) < n:
        s.update(status="not_determinable", text="The individual payment amounts were not all stored, so roundness cannot be described.")
    elif n < MIN_PAYMENTS:
        s.update(status="too_few_payments", text=few)
    else:
        rnd = sum(1 for o in ops if o["amount_stroops"] % STROOPS_PER_UNIT == 0)
        distinct = len({o["amount_stroops"] for o in ops})
        share = Decimal(rnd) / Decimal(len(ops))
        s["pattern_present"] = share >= Decimal(THRESHOLDS["round_amount_share"])
        s["values"] = {"round_payments": rnd, "payments": len(ops), "share_percent": _pct(rnd, len(ops)), "distinct_amounts": distinct}
        s["text"] = (f"{rnd} of {len(ops)} payments ({_pct(rnd, len(ops))}) were a whole number of units; {distinct} distinct amount(s) occurred. "
                     + ("Most payments had round amounts." if s["pattern_present"] else "Round amounts were not the common case."))
    out["signals"].append(s)

    # 3. return loops: only payments TO the target are collected, so a loop can be seen only as a self-payment
    s = _signal("return_loops", "self_payments", "Return flows")
    s["evidence"] = ["observations.activity.self_payments", "relationships.notes"]
    sp = act.get("self_payments", 0)
    s["values"] = {"self_payments": sp, "payment_count": n, "outgoing_payments_collected": False}
    s["pattern_present"] = False
    s["status"] = "not_determinable"
    s["text"] = (f"Only payments to the target are collected, so money sent back out or onward cannot be observed; a return loop cannot be established. "
                 f"{sp} of {n} counted payments were sent from the target address itself.")
    out["signals"].append(s)

    # 4. time of day (UTC hour of the payment)
    s = _signal("time_of_day", "daily_series", "Hour of day (UTC)")
    s["evidence"] = ["observations.operations"]
    if not ops or len(ops) < n:
        s.update(status="not_determinable", text="The individual payment times were not all stored, so the hour distribution cannot be described.")
    elif n < MIN_PAYMENTS:
        s.update(status="too_few_payments", text=few)
    else:
        hours = Counter(int(o["created_at"][11:13]) for o in ops)
        hour, cnt = min(hours.items(), key=lambda kv: (-kv[1], kv[0]))
        s["pattern_present"] = Decimal(cnt) / Decimal(len(ops)) >= Decimal(THRESHOLDS["busiest_hour_share"])
        s["values"] = {"busiest_hour_utc": hour, "payments_in_busiest_hour": cnt, "payments": len(ops), "share_percent": _pct(cnt, len(ops)),
                       "hours_with_payments": len(hours), "by_hour": {f"{h:02d}": c for h, c in sorted(hours.items())}}
        s["text"] = (f"{cnt} of {len(ops)} payments ({_pct(cnt, len(ops))}) fell in the {hour:02d}:00 UTC hour, the busiest of {len(hours)} hour(s) with payments. "
                     + ("Payments were concentrated in one hour." if s["pattern_present"] else "Payments were spread across hours."))
    out["signals"].append(s)
    return out
