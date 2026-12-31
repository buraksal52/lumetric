"""Key findings (REPORT-05).

A short, rule-based list (at most 5; fewer when the observations support fewer) of neutral statements generated ONLY from known observations in a stored result.
Each finding names its observation values and the evidence fields it rests on. Nothing is generated about relationships
that are unknown (a funder or fee payer that could not be established, edges that were truncated). The thresholds that
decide whether a finding is flagged are policy choices, recorded in the output with ``FINDINGS_VERSION``.

Wording rules: describe what was observed; never name intent, identity, ownership, or fraud; an address is not a person.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from app.core import refs as R
from app.core.signals import build_signals

FINDINGS_VERSION = "2.1"
MAX_FINDINGS = 5   # findings shown by default; flagged findings are always shown, the rest fill the remaining places
CATEGORIES = ("Concentration", "Timing", "Money trail", "Accounts")
CATEGORY = {"activity_overview": "Money trail", "top_payer_share": "Concentration", "payer_concentration": "Concentration",
            "self_payment_share": "Money trail", "amount_repeat": "Money trail", "payments_per_transaction": "Money trail",
            "fee_paid_by_target": "Money trail", "busiest_day_share": "Timing", "same_ledger": "Timing", "payment_regularity": "Timing",
            "single_fee_payer": "Accounts", "shared_funder": "Accounts", "payer_turnover": "Accounts"}
FROM_SIGNALS = ("amount_repeat", "payments_per_transaction", "same_ledger", "payment_regularity", "payer_turnover", "payer_concentration", "fee_paid_by_target")
THRESHOLDS = {"high_top_payer_share": "0.5", "high_self_payment_share": "0.2", "high_busiest_day_share": "0.5"}
THRESHOLD_NOTE = ("Example thresholds for flagging a finding; they are policy choices, not scientific limits. "
                  "A flagged finding is something to look at, not a conclusion.")
LIMITS = [
    "Findings describe observed payments only, within the stated coverage; they are not a fraud verdict.",
    "An address is not necessarily a person, and a shared creator or fee payer does not by itself show common control.",
]


def _share(part: int, whole: int) -> tuple[Decimal, str]:
    d = Decimal(part) / Decimal(whole)
    return d, f"{part * 100 // whole}%"


def _flag(share: Decimal, key: str) -> bool:
    return share >= Decimal(THRESHOLDS[key])


def generate_findings(result: dict[str, Any] | None, target: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"version": FINDINGS_VERSION, "thresholds": {**THRESHOLDS, "note": THRESHOLD_NOTE},
                           "coverage": None, "coverage_note": None, "categories": list(CATEGORIES), "default_limit": MAX_FINDINGS,
                           "findings": [], "limits": LIMITS}
    res = result or {}
    q = res.get("data_quality")
    if q:
        out["coverage"] = q.get("coverage")
        if q.get("coverage") != "complete":
            reasons = "; ".join(q.get("partial_reasons") or []) or "no reason recorded"
            out["coverage_note"] = f"The data coverage is {q.get('coverage')} ({reasons}). These findings describe only what was collected."
    act = (res.get("observations") or {}).get("activity")
    if not act or not act.get("payment_count"):
        return out
    rel = res.get("relationships") or {}
    n, p, vol = act["distinct_payers"], act["payment_count"], act["volume_stroops"]
    found: list[dict[str, Any]] = []
    ops = (res.get("observations") or {}).get("operations") or []
    ops_ok = bool(ops) and len(ops) >= p

    # 0. plain context so the list always states the basis of what follows
    found.append({
        "id": "activity_overview", "glossary": "payment_count", "flagged": False,
        "text": f"{p} payment(s) from {n} payer address(es) were counted in the period, {vol} stroops in total.",
        "values": {"payment_count": p, "distinct_payers": n, "volume_stroops": vol},
        "evidence": ["observations.activity.payment_count", "observations.activity.distinct_payers", "observations.activity.volume_stroops"],
        "refs": R.direct_operations(ops, "the counted payments") if ops_ok else R.none("The individual payments were not all stored.")})

    # 1. top-payer share (needs the complete edge list; truncated edges give no share)
    edges = rel.get("edges") or []
    if edges and not rel.get("edges_truncated") and vol > 0:
        top = max(edges, key=lambda e: e["volume_stroops"])
        share, pct = _share(top["volume_stroops"], vol)
        found.append({
            "id": "top_payer_share", "glossary": "top_payer_share", "flagged": _flag(share, "high_top_payer_share"),
            "text": f"The largest payer address supplied {pct} of the observed volume ({top['payment_count']} of {p} payments) among {n} payer address(es). An address is not necessarily a person.",
            "values": {"top_payer": top["source"], "top_payer_volume_stroops": top["volume_stroops"], "volume_stroops": vol, "share_percent": pct},
            "evidence": ["relationships.edges", "observations.activity.volume_stroops", "observations.activity.distinct_payers"],
            "refs": (R.direct_operations([o for o in ops if o["payer"] == top["source"]], "the counted payments of the largest payer address") if ops_ok
                     else R.none("The individual payments were not all stored."))})

    # 2. self-payment share
    sp = act.get("self_payments", 0)
    share, pct = _share(sp, p)
    found.append({
        "id": "self_payment_share", "glossary": "self_payments", "flagged": sp > 0 and _flag(share, "high_self_payment_share"),
        "text": (f"{sp} of {p} counted payments ({pct}) were sent from the target address itself." if sp
                 else f"None of the {p} counted payments was sent from the target address itself."),
        "values": {"self_payments": sp, "payment_count": p, "share_percent": pct},
        "evidence": ["observations.activity.self_payments", "observations.activity.payment_count"],
        "refs": (R.direct_operations([o for o in ops if o["payer"] == target], "the counted payments sent from the target address itself") if ops_ok and target
                 else R.none("The individual payments were not all stored, or the target address was not given."))})

    # 3. several payers whose looked-up transactions all had one fee payer
    fee = rel.get("fee_payers") or []
    looked = sum(f["transaction_count"] for f in fee)
    if len(fee) == 1 and looked >= 2 and n >= 2:
        f = fee[0]
        found.append({
            "id": "single_fee_payer", "glossary": "fee_payer", "flagged": True,
            "text": (f"One account paid the network fee of all {looked} looked-up transactions, which came from {n} payer addresses"
                     + (f" ({f['fee_bump_transactions']} of them as fee-bump transactions)" if f.get("fee_bump_transactions") else "")
                     + ". Paying fees for another account is a normal Stellar feature."),
            "values": {"fee_account": f["fee_account"], "transactions": looked, "payer_addresses": n, "fee_bump_transactions": f.get("fee_bump_transactions", 0)},
            "evidence": ["relationships.fee_payers", "observations.activity.distinct_payers"],
            "refs": R.none("Fee payers were established by looking up each transaction, but which transactions the fee payer paid for is counted, not listed per transaction, so no source list is attached.")})

    # 4. payer accounts with the same observed creator
    groups = rel.get("funder_groups") or {}
    known = sum(1 for f in (rel.get("funders") or []) if f["status"] == "observed")
    if groups and max(groups.values()) >= 2:
        k_funder, k = max(groups.items(), key=lambda kv: kv[1])
        found.append({
            "id": "shared_funder", "glossary": "funder", "flagged": True,
            "text": f"{k} of the {known} payer address(es) whose creator could be established were created by the same account. A shared creator does not by itself show common control.",
            "values": {"funder": k_funder, "accounts_created": k, "payers_with_observed_funder": known},
            "evidence": ["relationships.funder_groups", "relationships.funders"],
            "refs": R.direct_creations([f for f in rel.get("funders") or [] if f["status"] == "observed" and f.get("funder") == k_funder],
                                       "creation records of the payer addresses created by that account")})

    # 5. concentration in the busiest day
    daily = act.get("daily") or []
    if len(daily) >= 2:
        best = max(daily, key=lambda d: d["payment_count"])
        share, pct = _share(best["payment_count"], p)
        found.append({
            "id": "busiest_day_share", "glossary": "daily_series", "flagged": _flag(share, "high_busiest_day_share"),
            "text": f"{best['payment_count']} of {p} payments ({pct}) fell on {best['day']}, the busiest of {len(daily)} UTC days with payments.",
            "values": {"busiest_day": best["day"], "payments_that_day": best["payment_count"], "days_with_payments": len(daily), "share_percent": pct},
            "evidence": ["observations.activity.daily", "observations.activity.payment_count"],
            "refs": (R.direct_operations([o for o in ops if o["created_at"][:10] == best["day"]], f"the counted payments on {best['day']} (UTC)") if ops_ok
                     else R.none("The individual payments were not all stored."))})

    # findings from the new structural signals: only a present pattern becomes a finding; nothing is said about unknown data
    for sig in build_signals(res, target)["signals"]:
        if sig["id"] in FROM_SIGNALS and sig["status"] == "ok" and sig["pattern_present"]:
            found.append({"id": sig["id"], "glossary": sig["glossary"], "flagged": True, "text": sig["text"],
                          "values": {k: v for k, v in sig["values"].items() if not isinstance(v, (list, dict))}, "evidence": sig["evidence"],
                          "refs": sig["refs"]})

    # flagged first (stable order inside each group). Every finding is kept; flagged ones are always shown by default and the
    # unflagged ones fill the places left up to MAX_FINDINGS, the rest open under "show all".
    found.sort(key=lambda f: not f["flagged"])
    room = max(MAX_FINDINGS - sum(1 for f in found if f["flagged"]), 0)
    for f in found:
        f["category"] = CATEGORY[f["id"]]
        f["visible_by_default"] = f["flagged"] or room > 0
        if not f["flagged"] and f["visible_by_default"]:
            room -= 1
    out["findings"] = found
    return out
