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
    for s in out["signals"]:
        assert set(s) == {"id", "glossary", "title", "status", "pattern_present", "text", "values", "evidence"}   # no score / flag / colour
    assert "policy choices" in out["thresholds"]["note"]


def test_api_endpoint_and_errors():
    c, app = setup()
    a = make(c, T, decide=False)
    r = c.get(f"/analyses/{a}/signals")
    assert r.status_code == 200 and r.json()["analysis_id"] == a and [s["id"] for s in r.json()["signals"]] == ["payer_clusters", "amount_roundness", "return_loops", "time_of_day"]
    cl = next(s for s in r.json()["signals"] if s["id"] == "payer_clusters")
    assert cl["pattern_present"] and cl["values"]["clusters"][0]["creator"] == F      # fixture: both payers created by F
    assert next(s for s in r.json()["signals"] if s["id"] == "amount_roundness")["status"] == "too_few_payments"   # 3 payments
    assert c.get("/analyses/nope/signals").status_code == 404
    before = c.get(f"/analyses/{a}/evidence").json()
    assert c.get(f"/analyses/{a}/evidence").json() == before        # read-only; evidence unaffected
