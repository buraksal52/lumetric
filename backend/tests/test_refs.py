"""HACK-02: a source list is attached to a finding only when it is exactly what the rule used."""
from app.core.findings import generate_findings
from app.core.refs import MAX_ITEMS
from app.core.signals import build_signals
from tests.test_api import A, B, T

C = "GC" + "A" * 54


def op(i, payer, amount, day="2026-12-02", hour=10, tx=None):
    return {"operation_id": f"op{i}", "transaction_hash": tx or f"tx{i}", "created_at": f"{day}T{hour:02d}:10:{i % 60:02d}+00:00", "payer": payer,
            "amount_stroops": amount, "source_url": f"https://h/operations/op{i}"}


def result(ops, funders=None, outgoing=None):
    edges = {}
    for o in ops:
        e = edges.setdefault(o["payer"], {"source": o["payer"], "target": T, "payment_count": 0, "volume_stroops": 0, "operation_ids": [], "source_urls": [], "refs_truncated": False})
        e["payment_count"] += 1
        e["volume_stroops"] += o["amount_stroops"]
    days = sorted({o["created_at"][:10] for o in ops})
    daily = [{"day": d, "payment_count": sum(1 for o in ops if o["created_at"][:10] == d), "volume_stroops": 1, "distinct_payers": 1} for d in days]
    return {"data_quality": {"coverage": "complete", "partial_reasons": []},
            "observations": {"activity": {"payment_count": len(ops), "distinct_payers": len(edges), "volume_stroops": sum(o["amount_stroops"] for o in ops),
                                          "self_payments": sum(1 for o in ops if o["payer"] == T), "daily": daily}, "operations": ops},
            "relationships": {"edges": list(edges.values()), "edges_truncated": False, "fee_payers": [], "funders": funders or [], "funder_groups": {}},
            "outgoing": outgoing}


def ids(refs):
    return [i["id"] for i in refs["items"]]


def finding(r, fid):
    return next(f for f in generate_findings(r, T)["findings"] if f["id"] == fid)


def test_top_payer_and_self_payment_and_overview_list_exactly_their_own_payments():
    ops = [op(1, A, 100), op(2, A, 100), op(3, B, 10), op(4, T, 5, hour=11), op(5, A, 100)]
    r = result(ops)
    top = finding(r, "top_payer_share")["refs"]
    assert top["basis"] == "direct" and ids(top) == ["op1", "op2", "op5"] and top["total"] == 3 and top["items"][0]["url"] == "https://h/operations/op1"
    assert ids(finding(r, "self_payment_share")["refs"]) == ["op4"]
    ov = finding(r, "activity_overview")["refs"]
    assert ov["basis"] == "direct" and ov["total"] == 5


def test_busiest_day_lists_only_that_days_payments():
    ops = [op(1, A, 1, day="2026-12-02"), op(2, A, 1, day="2026-12-02"), op(3, B, 1, day="2026-12-02"), op(4, B, 1, day="2026-12-03")]
    assert ids(finding(result(ops), "busiest_day_share")["refs"]) == ["op1", "op2", "op3"]


def test_shared_funder_lists_only_the_creation_records_of_that_creators_accounts():
    funders = [{"account": A, "status": "observed", "funder": F1, "source_url": "https://h/ops/a", "reason": None},
               {"account": B, "status": "observed", "funder": F1, "source_url": "https://h/ops/b", "reason": None},
               {"account": C, "status": "observed", "funder": "GZ" + "B" * 54, "source_url": "https://h/ops/c", "reason": None}]
    r = result([op(1, A, 1), op(2, B, 1), op(3, C, 1)], funders=funders)
    r["relationships"]["funder_groups"] = {F1: 2, "GZ" + "B" * 54: 1}
    refs = finding(r, "shared_funder")["refs"]
    assert refs["basis"] == "direct" and ids(refs) == [A, B] and all(i["kind"] == "creation_record" for i in refs["items"])


F1 = "GF" + "C" * 54


def test_amount_repeat_and_shared_transaction_signals_list_only_matching_payments():
    ops = [op(1, A, 7), op(2, B, 7), op(3, C, 7), op(4, A, 9), op(5, B, 8, tx="txshared"), op(6, C, 11, tx="txshared")]
    sig = {s["id"]: s for s in build_signals(result(ops), T)["signals"]}
    assert ids(sig["amount_repeat"]["refs"]) == ["op1", "op2", "op3"]
    assert ids(sig["payments_per_transaction"]["refs"]) == ["op5", "op6"]
    assert ids(sig["same_ledger"]["refs"]) == [] or sig["same_ledger"]["refs"]["basis"] == "direct"


def test_signals_computed_from_all_payments_do_not_list_a_subset():
    ops = [op(i, A if i % 2 else B, 5 + i, hour=i % 3) for i in range(1, 9)]
    sig = {s["id"]: s for s in build_signals(result(ops), T)["signals"]}
    for sid in ("payment_regularity", "payer_concentration"):
        if sig[sid]["status"] == "ok":
            r = sig[sid]["refs"]
            assert r["basis"] == "all_inputs" and r["items"] == [] and r["total"] == 8 and "evidence file" in r["note"]


def test_fee_payer_finding_has_no_source_list_because_none_is_stored():
    r = result([op(1, A, 1), op(2, B, 1), op(3, C, 1)])
    r["relationships"]["fee_payers"] = [{"fee_account": F1, "transaction_count": 3, "fee_charged_stroops": 300, "fee_bump_transactions": 3}]
    refs = finding(r, "single_fee_payer")["refs"]
    assert refs["basis"] == "none" and refs["items"] == [] and "not listed per transaction" in refs["note"]


def test_undetermined_signal_and_missing_operations_give_no_list_instead_of_all_payments():
    r = result([op(1, A, 1)])
    r["observations"]["activity"]["payment_count"] = 3        # only 1 of 3 payments stored
    assert finding(r, "top_payer_share")["refs"]["basis"] == "none"
    sig = {s["id"]: s for s in build_signals(result([op(1, A, 1)]), T)["signals"]}
    assert sig["amount_roundness"]["status"] == "too_few_payments" and sig["amount_roundness"]["refs"]["basis"] == "none"


def test_long_lists_are_cut_but_the_total_is_kept():
    ops = [op(i, A, 1) for i in range(1, MAX_ITEMS + 11)]
    top = finding(result(ops), "top_payer_share")["refs"]
    assert top["total"] == MAX_ITEMS + 10 and top["shown"] == MAX_ITEMS == len(top["items"])


def test_return_flow_signal_lists_payments_sent_to_paying_addresses_only():
    og = {"status": "complete", "returned_to_payers_stroops": 5, "other_outgoing_stroops": 2, "payers_with_return": 1, "returned_share": "0.5000",
          "incoming_volume_stroops": 10, "operations": [{"operation_id": "o1", "recipient": A, "source_url": "https://h/o1", "transaction_hash": "x1"},
                                                        {"operation_id": "o2", "recipient": "GX" + "D" * 54, "source_url": "https://h/o2", "transaction_hash": "x2"}]}
    sig = {s["id"]: s for s in build_signals(result([op(1, A, 5), op(2, B, 5)], outgoing=og), T)["signals"]}
    assert ids(sig["return_loops"]["refs"]) == ["o1"]


def test_a_rule_that_matched_nothing_says_so_instead_of_listing_everything():
    r = result([op(1, A, 5), op(2, B, 5)])
    refs = finding(r, "self_payment_share")["refs"]
    assert refs["basis"] == "direct" and refs["total"] == 0 and refs["items"] == [] and "nothing to link" in refs["note"]
