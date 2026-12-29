from datetime import datetime, timezone

from app.core.collector import CollectionResult
from app.core.outgoing import build_outgoing
from app.core.signals import build_signals
from app.schemas.analysis import Asset, Coverage, DataQuality, PaymentOperation

T = "GAIPQXYCAOKKK6LADPYJ34SIIZX3B35IJUFBZJZ2QUWVM6JQOTFC6MLE"
A = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
B = "GAYTWNZ5NKCNDCCAWU3US4JLIMRDHHEBPZEVRCHCA6HAV7BSL2MFNHQR"
X = "GCGSAFWZ5N62GIIHIHICZQO663LPRSXDPMXAMN2KS4ONMXUYPIBWUTZY"


def op(i, frm, to, stroops):
    return PaymentOperation(operation_id=str(i), transaction_hash=f"t{i}", transaction_successful=True,
                            created_at=datetime(2026, 12, 1, 0, 0, i, tzinfo=timezone.utc), payer=frm, recipient=to,
                            asset=Asset.native(), amount_stroops=stroops, source_url=f"https://h/{i}")


def col(incoming, outgoing, excluded=None):
    return CollectionResult(incoming, DataQuality(source="x", coverage=Coverage.COMPLETE, pages_fetched=1, records_seen=1),
                            {}, 0, outgoing, excluded or {})


IN = [op(1, A, T, 600), op(2, B, T, 400)]


def test_no_outgoing_payments_is_zero_when_complete():
    o = build_outgoing(col(IN, []), T, 1000, Coverage.COMPLETE)
    assert o["status"] == "complete" and o["returned_to_payers_stroops"] == 0 and o["returned_share"] == "0.0000"
    assert o["net_remaining_stroops"] == 1000 and o["payers_with_return"] == 0


def test_full_partial_and_other_returns():
    full = build_outgoing(col(IN, [op(3, T, A, 600), op(4, T, B, 400)]), T, 1000, Coverage.COMPLETE)
    assert full["returned_share"] == "1.0000" and full["net_remaining_stroops"] == 0 and full["payers_with_return"] == 2
    part = build_outgoing(col(IN, [op(3, T, A, 100), op(4, T, X, 50)]), T, 1000, Coverage.COMPLETE)
    assert (part["returned_to_payers_stroops"], part["other_outgoing_stroops"], part["outgoing_total_stroops"]) == (100, 50, 150)
    assert part["returned_share"] == "0.1000" and part["net_remaining_stroops"] == 900
    over = build_outgoing(col(IN, [op(3, T, A, 1500)]), T, 1000, Coverage.COMPLETE)
    assert over["net_remaining_stroops"] == -500 and over["returned_share"] == "1.5000"


def test_share_rounds_half_up_with_exact_arithmetic():
    o = build_outgoing(col([op(1, A, T, 30000)], [op(2, T, A, 1)]), T, 30000, Coverage.COMPLETE)
    assert o["returned_share"] == "0.0000"                      # 1/30000 = 0.0000333...
    o = build_outgoing(col([op(1, A, T, 20000)], [op(2, T, A, 1)]), T, 20000, Coverage.COMPLETE)
    assert o["returned_share"] == "0.0001"                      # 0.00005 rounds half up


def test_truncated_collection_states_no_total_or_share():
    o = build_outgoing(col(IN, [op(3, T, A, 600)]), T, 1000, Coverage.PARTIAL)
    assert o["status"] == "partial" and o["reason"]
    assert all(o[k] is None for k in ("outgoing_total_stroops", "returned_to_payers_stroops", "returned_share", "net_remaining_stroops"))


def test_zero_incoming_volume_gives_no_share():
    o = build_outgoing(col([], [op(3, T, A, 5)]), T, 0, Coverage.COMPLETE)
    assert o["returned_share"] is None and o["net_remaining_stroops"] is None and o["outgoing_total_stroops"] == 5


def _result(outgoing):
    ops = [{"operation_id": str(i), "transaction_hash": f"t{i}", "created_at": f"2026-12-01T00:00:0{i}+00:00", "payer": A, "amount_stroops": 10, "source_url": None}
           for i in range(1, 7)]
    return {"observations": {"activity": {"payment_count": 6, "self_payments": 0, "volume_stroops": 60}, "operations": ops},
            "data_quality": {"coverage": "complete"}, "outgoing": outgoing}


def _rl(res):
    return next(s for s in build_signals(res, T)["signals"] if s["id"] == "return_loops")


def test_return_loops_signal_uses_outgoing_only_when_complete():
    old = _rl(_result(None))
    assert old["status"] == "not_determinable" and old["pattern_present"] is False and "before payments sent" in old["text"]
    trunc = _rl(_result(build_outgoing(col(IN, [op(3, T, A, 5)]), T, 1000, Coverage.PARTIAL)))
    assert trunc["status"] == "not_determinable"
    none = _rl(_result(build_outgoing(col(IN, []), T, 1000, Coverage.COMPLETE)))
    assert none["status"] == "ok" and none["pattern_present"] is False and none["values"]["returned_share"] == "0.0000"
    some = _rl(_result(build_outgoing(col(IN, [op(3, T, A, 250)]), T, 1000, Coverage.COMPLETE)))
    assert some["pattern_present"] is True and "25.00%" in some["text"] and some["values"]["payers_with_return"] == 1
    for s in (old, trunc, none, some):
        assert not any(w in s["text"].lower() for w in ("fraud", "suspicious", "wash", "fake", "scam"))
