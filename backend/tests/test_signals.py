import json

from app.core.signals import build_signals
from tests.test_batch_comparison import fetch_any_target_factory, make, setup
from tests.test_api import A, B, F, T

BANNED = ("fraud", "scam", "bot ", "sybil", "suspicious", "malicious", "attacker", "criminal", "guilty", "wash")


def ops(amounts, hours):
    return [{"operation_id": str(i), "transaction_hash": f"t{i}", "created_at": f"2026-12-02T{h:02d}:10:00+00:00", "payer": A,
             "amount_stroops": a, "source_url": "u"} for i, (a, h) in enumerate(zip(amounts, hours))]


def res(amounts, hours, funders=None, self_payments=0, coverage="complete"):
    o = ops(amounts, hours)
    return {"data_quality": {"coverage": coverage, "partial_reasons": ["x"] if coverage != "complete" else []},
            "observations": {"activity": {"payment_count": len(o), "self_payments": self_payments}, "operations": o},
            "relationships": {"funders": funders if funders is not None else []}}


def sig(r, sid):
    return next(s for s in build_signals(r)["signals"] if s["id"] == sid)


def funder(acc, creator, status="observed"):
    return {"account": acc, "status": status, "funder": creator if status == "observed" else None}


def test_round_amounts_with_and_without_the_pattern():
    U = 10_000_000
    s = sig(res([U, 2 * U, 3 * U, 5 * U, 7 * U], [1, 2, 3, 4, 5]), "amount_roundness")
    assert s["pattern_present"] and s["values"]["round_payments"] == 5 and s["values"]["share_percent"] == "100%"
    s = sig(res([U + 1, 2 * U + 5, 3 * U + 7, 5 * U, 7 * U + 3], [1, 2, 3, 4, 5]), "amount_roundness")
    assert not s["pattern_present"] and s["values"]["round_payments"] == 1 and "not the common case" in s["text"]
    assert sig(res([U, U, U, U, U + 1], [1] * 5), "amount_roundness")["pattern_present"]       # exactly 80% -> present
    assert not sig(res([U, U, U, U + 1, U + 1], [1] * 5), "amount_roundness")["pattern_present"]   # 60%


def test_time_of_day_with_and_without_the_pattern():
    r = res([1] * 6, [3, 3, 3, 3, 9, 15])
    s = sig(r, "time_of_day")
    assert s["pattern_present"] and s["values"]["busiest_hour_utc"] == 3 and s["values"]["payments_in_busiest_hour"] == 4
    assert s["values"]["by_hour"] == {"03": 4, "09": 1, "15": 1}
    s = sig(res([1] * 6, [0, 4, 8, 12, 16, 20]), "time_of_day")
    assert not s["pattern_present"] and "spread" in s["text"]
    assert sig(res([1] * 6, [3, 3, 3, 9, 15, 20]), "time_of_day")["pattern_present"]   # exactly 50%


def test_payer_clusters_use_only_observed_creators():
    c1 = [funder(A, F), funder(B, F), funder(T, B, "unknown")]
    s = sig(res([1] * 5, [1] * 5, c1), "payer_clusters")
    assert s["pattern_present"] and s["values"]["clusters"] == [{"creator": F, "payer_addresses": sorted([A, B])}]
    assert s["values"]["payers_creator_unknown"] == 1
    s = sig(res([1] * 5, [1] * 5, [funder(A, F), funder(B, A), funder(T, None, "unknown")]), "payer_clusters")
    assert not s["pattern_present"] and s["values"]["clusters"] == []
    assert sig(res([1] * 5, [1] * 5, []), "payer_clusters")["status"] == "not_determinable"
    # unknown creators are never grouped together
    s = sig(res([1] * 5, [1] * 5, [funder(A, None, "unknown"), funder(B, None, "unknown")]), "payer_clusters")
    assert not s["pattern_present"]


def test_return_loops_are_never_claimed():
    s = sig(res([1] * 5, [1] * 5, self_payments=3), "return_loops")
    assert s["status"] == "not_determinable" and not s["pattern_present"] and s["values"]["self_payments"] == 3
    assert s["values"]["outgoing_payments_collected"] is False and "cannot be established" in s["text"]


def test_too_few_payments_and_missing_data_give_no_pattern():
    r = res([10_000_000] * 3, [1] * 3)
    for sid in ("amount_roundness", "time_of_day"):
        s = sig(r, sid)
        assert s["status"] == "too_few_payments" and not s["pattern_present"] and s["values"] == {}
    r = res([1] * 5, [1] * 5)
    r["observations"]["operations"] = []
    assert sig(r, "amount_roundness")["status"] == "not_determinable" and sig(r, "time_of_day")["status"] == "not_determinable"
    assert build_signals(None)["signals"] == [] and build_signals({"observations": {"activity": {"payment_count": 0}}})["signals"] == []


def test_never_a_verdict_no_score_and_partial_coverage_is_noted():
    out = build_signals(res([10_000_000] * 6, [3] * 6, [funder(A, F), funder(B, F)], coverage="partial"))
    assert "partial" in out["coverage_note"] and any("not a fraud verdict" in l for l in out["limits"])
    text = json.dumps(out).lower().replace("not a fraud verdict", "")
    assert not any(w in text for w in BANNED), [w for w in BANNED if w in text]
    assert {s["id"] for s in out["signals"]} >= {"amount_repeat", "same_ledger", "payment_regularity"} and out["version"] == "1.4"
    for s in out["signals"]:
        assert set(s) == {"id", "glossary", "title", "status", "pattern_present", "text", "values", "evidence", "refs"}   # no score / flag / colour
    assert "policy choices" in out["thresholds"]["note"]


def test_api_endpoint_and_errors():
    c, app = setup()
    a = make(c, T, decide=False)
    r = c.get(f"/analyses/{a}/signals")
    assert r.status_code == 200 and r.json()["analysis_id"] == a and [s["id"] for s in r.json()["signals"]] == ["payer_clusters", "amount_roundness", "return_loops", "time_of_day", "amount_repeat", "payments_per_transaction", "same_ledger", "payment_regularity", "payer_turnover", "payer_concentration", "fee_paid_by_target"]
    cl = next(s for s in r.json()["signals"] if s["id"] == "payer_clusters")
    assert cl["pattern_present"] and cl["values"]["clusters"][0]["creator"] == F      # fixture: both payers created by F
    assert next(s for s in r.json()["signals"] if s["id"] == "amount_roundness")["status"] == "too_few_payments"   # 3 payments
    assert c.get("/analyses/nope/signals").status_code == 404
    before = c.get(f"/analyses/{a}/evidence").json()
    assert c.get(f"/analyses/{a}/evidence").json() == before        # read-only; evidence unaffected


# ---- SIG-01: signals added in version 1.2 ----
def many(times, payers=None, amounts=None, txs=None):
    k = len(times)
    o = ops(amounts or [1] * k, [0] * k)
    for i, t in enumerate(times):
        o[i]["created_at"] = t
        o[i]["payer"] = (payers or [A] * k)[i]
        o[i]["transaction_hash"] = (txs or [f"t{i}" for i in range(k)])[i]
    return o


def sres(o, edges=None, fee=None, truncated=False):
    return {"data_quality": {"coverage": "complete"}, "observations": {"activity": {"payment_count": len(o), "self_payments": 0}, "operations": o},
            "relationships": {"funders": [], "edges": edges or [], "edges_truncated": truncated, "fee_payers": fee or []}}


def at(sec):
    return f"2026-12-02T00:{sec // 60:02d}:{sec % 60:02d}+00:00"


def test_amount_repeat_at_and_around_the_threshold():
    mk = lambda amts: sig(sres(many([at(i * 10) for i in range(len(amts))], amounts=amts)), "amount_repeat")
    assert mk([5, 5, 5, 1, 2])["pattern_present"]                  # 3 of 5 = 60%, at least 3 payments
    s = mk([5, 5, 5, 5, 1, 2]); assert s["pattern_present"] and s["values"]["payments_with_that_amount"] == 4
    assert mk([5, 5, 5, 1, 2, 3])["pattern_present"]                # exactly 3 of 6 = 50%
    assert not mk([5, 5, 1, 2, 3, 4])["pattern_present"] and not mk([5, 5, 1, 2, 3, 4, 6])["pattern_present"]   # 2 payments: below the count minimum
    assert mk([5, 5, 5])["status"] == "too_few_payments"


def test_payments_per_transaction_and_same_ledger():
    t = [at(0), at(0), at(0), at(30), at(60), at(90)]
    s = sig(sres(many(t, txs=["a", "a", "b", "b", "c", "d"])), "payments_per_transaction")
    assert s["pattern_present"] and s["values"]["payments_sharing_a_transaction"] == 4 and s["values"]["most_payments_in_one_transaction"] == 2
    assert not sig(sres(many(t, txs=["a", "b", "c", "d", "e", "f"])), "payments_per_transaction")["pattern_present"]
    s = sig(sres(many(t)), "same_ledger")
    assert s["pattern_present"] and s["values"]["payments_in_busiest_ledger"] == 3 and s["values"]["share_percent"] == "50%"
    assert not sig(sres(many([at(i * 10) for i in range(6)])), "same_ledger")["pattern_present"]


def test_payment_regularity_uses_the_exact_variation_limit():
    even = sig(sres(many([at(i * 60) for i in range(6)])), "payment_regularity")
    assert even["pattern_present"] and even["values"]["mean_gap_seconds"] == "60.00" and even["values"]["gaps"] == 5
    assert sig(sres(many([at(s_) for s_ in (0, 5, 10, 200, 205, 400)])), "payment_regularity")["pattern_present"] is False
    # gaps 45, 60, 75 repeated: spread is 25% of the mean at most -> present; widening one gap breaks it
    assert sig(sres(many([at(s_) for s_ in (0, 45, 105, 180, 225, 285)])), "payment_regularity")["pattern_present"]
    assert not sig(sres(many([at(s_) for s_ in (0, 30, 105, 180, 225, 285)])), "payment_regularity")["pattern_present"]
    same = sig(sres(many([at(0)] * 6)), "payment_regularity")
    assert same["status"] == "not_determinable" and not same["pattern_present"]
    assert sig(sres(many([at(0), at(60), at(120)])), "payment_regularity")["status"] == "too_few_payments"


def test_payer_turnover_new_returning_and_the_daily_series():
    payers = ["P1", "P2", "P3", "P4", "P5", "P1"]
    o = many([f"2026-12-0{d}T01:00:00+00:00" for d in (2, 2, 2, 3, 3, 3)], payers=payers)
    s = sig(sres(o), "payer_turnover")
    assert s["values"]["payers"] == 5 and s["values"]["paid_once"] == 4 and s["values"]["share_percent"] == "80%" and s["pattern_present"]   # exactly 80%
    assert s["values"]["by_day"] == [{"day": "2026-12-02", "new_payers": 3, "returning_payers": 0, "cumulative_payers": 3},
                                      {"day": "2026-12-03", "new_payers": 2, "returning_payers": 1, "cumulative_payers": 5}]
    o2 = many([at(i * 10) for i in range(7)], payers=["P1", "P2", "P3", "P4", "P5", "P1", "P2"])
    assert not sig(sres(o2), "payer_turnover")["pattern_present"]               # 3 of 5 paid once
    assert sig(sres(many([at(i * 10) for i in range(5)], payers=["P1", "P2", "P3", "P1", "P2"])), "payer_turnover")["status"] == "too_few_payments"


def test_payer_concentration_hhi_boundary_and_missing_edges():
    def e(v): return {"source": "G", "volume_stroops": v}
    o = many([at(i * 10) for i in range(6)])
    four = sig(sres(o, [e(25)] * 4), "payer_concentration")            # HHI exactly 2500
    assert four["pattern_present"] and four["values"]["hhi"] == 2500 and four["values"]["top3_share_percent"] == "75%"
    five = sig(sres(o, [e(20)] * 5), "payer_concentration")
    assert not five["pattern_present"] and five["values"]["hhi"] == 2000
    assert sig(sres(o, [e(20)] * 5, truncated=True), "payer_concentration")["status"] == "not_determinable"
    assert sig(sres(o, []), "payer_concentration")["status"] == "not_determinable"


def test_fee_paid_by_target():
    o = many([at(i * 10) for i in range(6)])
    fee = lambda a, b: [{"fee_account": T, "transaction_count": a}, {"fee_account": "GOTHER", "transaction_count": b}]
    s = build_signals(sres(o, fee=fee(2, 2)), T)["signals"][-1]
    assert s["id"] == "fee_paid_by_target" and s["pattern_present"] and s["values"] == {"transactions_looked_up": 4, "fee_paid_by_target": 2, "share_percent": "50%"}
    assert not build_signals(sres(o, fee=fee(1, 3)), T)["signals"][-1]["pattern_present"]
    assert build_signals(sres(o, fee=fee(1, 1)), T)["signals"][-1]["status"] == "too_few_payments"
    assert build_signals(sres(o, fee=fee(2, 2)))["signals"][-1]["status"] == "not_determinable"      # no target given
