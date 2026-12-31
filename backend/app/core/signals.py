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
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.core import refs as R

SIGNALS_VERSION = "1.4"
MIN_PAYMENTS = 5
STROOPS_PER_UNIT = 10_000_000
THRESHOLDS = {"round_amount_share": "0.8", "busiest_hour_share": "0.5", "min_payments": str(MIN_PAYMENTS),
              "min_cluster_size": "2",
              "repeat_amount_share": "0.5", "repeat_amount_min_count": "3",           # SIG-01
              "shared_transaction_share": "0.5", "same_close_time_share": "0.5",
              "gap_cv_max": "0.25",                                                   # variation of the time between payments
              "payers_paid_once_share": "0.8", "min_payers_for_turnover": "5",
              "hhi_min": "2500",                                                      # 0-10000 scale
              "return_min_stroops": "1",                                              # any observed return makes the pattern present (DATA-10)
              "target_fee_share": "0.5", "min_transactions_for_fee": "3"}
THRESHOLD_NOTE = ("Descriptive thresholds for saying a pattern is present; they are policy choices, not scientific limits. "
                  "A present pattern is supporting information, not a conclusion about any account.")
LIMITS = [
    "Structural signals are supporting information, not a fraud verdict and not a label for any address.",
    "An address is not necessarily a person; a shared creator, round amounts or a busy hour have many ordinary explanations.",
    "Signals describe only the payments collected for this period, within the stated coverage.",
]


def _share_pct(share: str) -> str:
    return f"{(Decimal(share) * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%"


def _pct(part: int, whole: int) -> str:
    return f"{part * 100 // whole}%"


def _signal(sid: str, glossary: str | None, title: str) -> dict[str, Any]:
    return {"id": sid, "glossary": glossary, "title": title, "status": "ok", "pattern_present": False, "text": "", "values": {}, "evidence": [],
            "refs": R.none("No source list: this signal could not be described from the collected data.")}


def build_signals(result: dict[str, Any] | None, target: str | None = None) -> dict[str, Any]:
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
        members = {a for v in big.values() for a in v}
        s["refs"] = R.direct_creations([f for f in rel.get("funders") or [] if f.get("account") in members and f.get("status") == "observed"],
                                       "creation records of the payer addresses that share a creator")
        s["text"] = (f"{len(big)} group(s) of payer addresses share the same observed creator account; creators of {unknown} payer address(es) could not be established."
                     if big else f"No two payer addresses with an established creator share one creator; creators of {unknown} payer address(es) could not be established.")
    out["signals"].append(s)

    # 2. amount roundness: amounts that are a whole number of units (1 unit = 10,000,000 stroops)
    s = _signal("amount_roundness", "amount_roundness", "Round payment amounts")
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
        s["refs"] = R.direct_operations([o for o in ops if o["amount_stroops"] % STROOPS_PER_UNIT == 0], "the payments with a whole-number amount")
        s["text"] = (f"{rnd} of {len(ops)} payments ({_pct(rnd, len(ops))}) were a whole number of units; {distinct} distinct amount(s) occurred. "
                     + ("Most payments had round amounts." if s["pattern_present"] else "Round amounts were not the common case."))
    out["signals"].append(s)

    # 3. return loops (DATA-10): payments sent back out by the target to the addresses that paid it
    s = _signal("return_loops", "returned_share", "Return flows")
    s["evidence"] = ["outgoing", "observations.activity.self_payments"]
    sp = act.get("self_payments", 0)
    og = res.get("outgoing")
    s["values"] = {"self_payments": sp, "payment_count": n, "outgoing_payments_collected": bool(og and og.get("status") == "complete")}
    if not og or og.get("status") != "complete" or og.get("returned_to_payers_stroops") is None:
        why = ("this analysis was made before payments sent by the target were collected" if not og
               else "the collection was not complete, so payments sent by the target may be missing")
        s.update(status="not_determinable", pattern_present=False,
                 text=f"Whether money was sent back to the paying addresses cannot be established: {why}. "
                      f"{sp} of {n} counted payments were sent from the target address itself.")
    else:
        ret = og["returned_to_payers_stroops"]
        s["values"].update(returned_to_payers_stroops=ret, other_outgoing_stroops=og["other_outgoing_stroops"],
                           payers_with_return=og["payers_with_return"], returned_share=og["returned_share"],
                           incoming_volume_stroops=og["incoming_volume_stroops"])
        payers = {o["payer"] for o in ops if o["payer"] != target}
        s["refs"] = R.direct_operations([o for o in og.get("operations") or [] if o["recipient"] in payers], "payments the target sent to addresses that paid it")
        s["pattern_present"] = ret >= int(THRESHOLDS["return_min_stroops"])
        s["text"] = (f"{og['payers_with_return']} paying address(es) received {ret} stroops back from the target in this period"
                     + (f" ({_share_pct(og['returned_share'])} of the counted incoming volume)" if og.get("returned_share") is not None else "")
                     + f"; {og['other_outgoing_stroops']} stroops went to other addresses. This describes money movement only.")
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
        s["refs"] = R.direct_operations([o for o in ops if int(o["created_at"][11:13]) == hour], f"the payments in the {hour:02d}:00 UTC hour")
        s["text"] = (f"{cnt} of {len(ops)} payments ({_pct(cnt, len(ops))}) fell in the {hour:02d}:00 UTC hour, the busiest of {len(hours)} hour(s) with payments. "
                     + ("Payments were concentrated in one hour." if s["pattern_present"] else "Payments were spread across hours."))
    out["signals"].append(s)

    ops_ok = bool(ops) and len(ops) >= n
    complete_ops = lambda s_: s_.update(status="not_determinable", text="The individual payments were not all stored, so this cannot be described.")  # noqa: E731

    # 5. exact repeat of one amount (separate from roundness)
    s = _signal("amount_repeat", "amount_repeat", "One exact amount repeated")
    s["evidence"] = ["observations.operations"]
    if not ops_ok:
        complete_ops(s)
    elif n < MIN_PAYMENTS:
        s.update(status="too_few_payments", text=few)
    else:
        amounts = Counter(o["amount_stroops"] for o in ops)
        amt, cnt = min(amounts.items(), key=lambda kv: (-kv[1], kv[0]))
        s["pattern_present"] = cnt >= int(THRESHOLDS["repeat_amount_min_count"]) and cnt * 2 >= len(ops)
        s["values"] = {"most_common_amount_stroops": amt, "payments_with_that_amount": cnt, "payments": len(ops), "share_percent": _pct(cnt, len(ops)),
                       "distinct_amounts": len(amounts)}
        s["refs"] = R.direct_operations([o for o in ops if o["amount_stroops"] == amt], "the payments with the most common amount")
        s["text"] = (f"{cnt} of {len(ops)} payments ({_pct(cnt, len(ops))}) had exactly the same amount, {amt} stroops; {len(amounts)} distinct amount(s) occurred. "
                     + ("One exact amount was repeated in most payments." if s["pattern_present"] else "No single amount was repeated in most payments."))
    out["signals"].append(s)

    # 6. several counted payments inside one transaction
    s = _signal("payments_per_transaction", "payments_per_transaction", "Payments sharing a transaction")
    s["evidence"] = ["observations.operations"]
    if not ops_ok:
        complete_ops(s)
    elif n < MIN_PAYMENTS:
        s.update(status="too_few_payments", text=few)
    else:
        per_tx = Counter(o["transaction_hash"] for o in ops)
        shared = sum(c for c in per_tx.values() if c >= 2)
        s["pattern_present"] = shared * 2 >= len(ops)
        s["values"] = {"transactions": len(per_tx), "payments": len(ops), "payments_sharing_a_transaction": shared, "share_percent": _pct(shared, len(ops)),
                       "most_payments_in_one_transaction": max(per_tx.values())}
        s["refs"] = R.direct_operations([o for o in ops if per_tx[o["transaction_hash"]] >= 2], "the payments that share a transaction with another counted payment")
        s["text"] = (f"{len(ops)} payments were made in {len(per_tx)} transaction(s); {shared} of them ({_pct(shared, len(ops))}) shared a transaction with another counted payment. "
                     + ("Most payments were grouped into shared transactions." if s["pattern_present"] else "Most payments were made one per transaction."))
    out["signals"].append(s)

    # 7. several counted payments with the same ledger close time (an operation's time is its ledger's close time)
    s = _signal("same_ledger", "same_ledger", "Payments in the same ledger")
    s["evidence"] = ["observations.operations"]
    if not ops_ok:
        complete_ops(s)
    elif n < MIN_PAYMENTS:
        s.update(status="too_few_payments", text=few)
    else:
        closes = Counter(o["created_at"] for o in ops)
        when, cnt = min(closes.items(), key=lambda kv: (-kv[1], kv[0]))
        s["pattern_present"] = cnt * 2 >= len(ops)
        s["values"] = {"busiest_close_time": when, "payments_in_busiest_ledger": cnt, "payments": len(ops), "share_percent": _pct(cnt, len(ops)),
                       "distinct_ledger_close_times": len(closes)}
        s["refs"] = R.direct_operations([o for o in ops if o["created_at"] == when], "the payments with the most common ledger close time")
        s["text"] = (f"{cnt} of {len(ops)} payments ({_pct(cnt, len(ops))}) had the same ledger close time, {when}; {len(closes)} distinct close time(s) occurred. "
                     + ("Payments were bunched into one ledger." if s["pattern_present"] else "Payments were spread over several ledgers."))
    out["signals"].append(s)

    # 8. regularity of the time between payments: present when the spread of the gaps is at most 25% of their mean
    s = _signal("payment_regularity", "payment_regularity", "Regularity of the time between payments")
    s["evidence"] = ["observations.operations"]
    if not ops_ok:
        complete_ops(s)
    elif n < MIN_PAYMENTS:
        s.update(status="too_few_payments", text=few)
    else:
        times = sorted(int(datetime.fromisoformat(o["created_at"]).timestamp()) for o in ops)
        gaps = [b - a for a, b in zip(times, times[1:])]
        k, total, sq = len(gaps), sum(gaps), sum(g * g for g in gaps)
        if total == 0:
            s.update(status="not_determinable", text="All counted payments share one ledger close time, so there are no gaps to describe.")
        else:
            cv_max = Decimal(THRESHOLDS["gap_cv_max"])
            # variance = (k*sq - total^2) / k^2, mean^2 = total^2 / k^2; present when variance <= cv_max^2 * mean^2 (exact, no square root)
            s["pattern_present"] = Decimal(k * sq - total * total) <= cv_max * cv_max * Decimal(total * total)
            mean = (Decimal(total) / Decimal(k)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            s["refs"] = R.all_inputs(len(ops), "all counted payments")
            s["values"] = {"gaps": k, "mean_gap_seconds": format(mean, "f"), "shortest_gap_seconds": min(gaps), "longest_gap_seconds": max(gaps)}
            s["text"] = (f"{k} gaps between consecutive payments averaged {format(mean, 'f')} seconds (shortest {min(gaps)}, longest {max(gaps)}). "
                         + ("The gaps were close to even." if s["pattern_present"] else "The gaps varied widely."))
    out["signals"].append(s)

    # 9. new and returning payers within the collected period (history before the period is unknown)
    s = _signal("payer_turnover", "payer_turnover", "New and returning payers")
    s["evidence"] = ["observations.operations"]
    if not ops_ok:
        complete_ops(s)
    else:
        per_payer = Counter(o["payer"] for o in ops)
        if n < MIN_PAYMENTS or len(per_payer) < int(THRESHOLDS["min_payers_for_turnover"]):
            s.update(status="too_few_payments", text=f"{len(per_payer)} payer address(es) and {n} payment(s) were counted; at least {THRESHOLDS['min_payers_for_turnover']} payer addresses "
                                                     f"and {MIN_PAYMENTS} payments are needed before this is described.")
        else:
            once = sum(1 for c in per_payer.values() if c == 1)
            seen: set[str] = set()
            days: dict[str, dict[str, set[str]]] = {}
            for o in sorted(ops, key=lambda o: o["created_at"]):
                d = days.setdefault(o["created_at"][:10], {"new": set(), "returning": set()})
                (d["returning"] if o["payer"] in seen else d["new"]).add(o["payer"])
                seen.add(o["payer"])
            by_day, cum = [], 0
            for day in sorted(days):
                cum += len(days[day]["new"])
                by_day.append({"day": day, "new_payers": len(days[day]["new"]), "returning_payers": len(days[day]["returning"] - days[day]["new"]), "cumulative_payers": cum})
            s["refs"] = R.all_inputs(len(ops), "all counted payments")
            s["pattern_present"] = once * 100 >= int(Decimal(THRESHOLDS["payers_paid_once_share"]) * 100) * len(per_payer)
            s["values"] = {"payers": len(per_payer), "paid_once": once, "share_percent": _pct(once, len(per_payer)), "by_day": by_day}
            s["text"] = (f"{once} of {len(per_payer)} payer addresses ({_pct(once, len(per_payer))}) paid only once in the period. New means new to the collected period; earlier history is unknown. "
                         + ("Most payer addresses paid once." if s["pattern_present"] else "Many payer addresses paid more than once."))
    out["signals"].append(s)

    # 10. payer concentration: HHI on the 0-10,000 scale and the top-3 share, from the complete edge list only
    s = _signal("payer_concentration", "payer_concentration", "How concentrated the payers are")
    s["evidence"] = ["relationships.edges", "relationships.edges_truncated"]
    edges = rel.get("edges") or []
    vols = sorted((e["volume_stroops"] for e in edges), reverse=True)
    total = sum(vols)
    if not edges or rel.get("edges_truncated") or total <= 0:
        s.update(status="not_determinable", text="The complete list of payer addresses and their volumes is not available, so concentration cannot be described.")
    elif n < MIN_PAYMENTS:
        s.update(status="too_few_payments", text=few)
    else:
        sq = sum(v * v for v in vols)
        hhi = 10000 * sq // (total * total)
        s["pattern_present"] = 10000 * sq >= int(THRESHOLDS["hhi_min"]) * total * total
        top3 = sum(vols[:3])
        s["refs"] = R.all_inputs(n, "all counted payments")
        s["values"] = {"payers": len(vols), "top_payer_share_percent": _pct(vols[0], total), "top3_share_percent": _pct(top3, total), "hhi": hhi}
        s["text"] = (f"The largest payer address supplied {_pct(vols[0], total)} of the volume and the three largest {_pct(top3, total)}; the concentration index (HHI, 0-10,000) is {hhi}. "
                     + ("Volume was concentrated in few payer addresses." if s["pattern_present"] else "Volume was spread over many payer addresses."))
    out["signals"].append(s)

    # 11. network fee paid by the target itself, over the transactions that were looked up
    s = _signal("fee_paid_by_target", "fee_paid_by_target", "Fees paid by the target itself")
    s["evidence"] = ["relationships.fee_payers"]
    fee = rel.get("fee_payers") or []
    looked = sum(f["transaction_count"] for f in fee)
    if not target:
        s.update(status="not_determinable", text="The target address was not given, so fee payers cannot be compared with it.")
    elif looked < int(THRESHOLDS["min_transactions_for_fee"]):
        s.update(status="too_few_payments", text=f"Only {looked} transaction(s) were looked up for their fee payer; at least {THRESHOLDS['min_transactions_for_fee']} are needed before this is described.")
    else:
        mine = sum(f["transaction_count"] for f in fee if f["fee_account"] == target)
        s["refs"] = R.none("Fee payers were established by looking up each transaction, but which transactions each fee payer paid for is counted, not listed per transaction, so no source list is attached.")
        s["pattern_present"] = mine * 2 >= looked
        s["values"] = {"transactions_looked_up": looked, "fee_paid_by_target": mine, "share_percent": _pct(mine, looked)}
        s["text"] = (f"The target address paid the network fee of {mine} of {looked} looked-up transactions ({_pct(mine, looked)}). Paying fees is a normal Stellar feature. "
                     + ("Most looked-up transactions had their fee paid by the target." if s["pattern_present"] else "Most looked-up transactions had their fee paid by another account."))
    out["signals"].append(s)
    return out
