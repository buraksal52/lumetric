import json
import re

from app.core.evidence import verify_evidence
from app.core.findings import MAX_FINDINGS, THRESHOLDS, generate_findings
from tests.test_api import A, B, T
from tests.test_evidence import run

BANNED = re.compile(r"fraud(?!\s+verdict)|suspicious|fake|bot\b|sybil|wash|manipulat|same owner|controlled by|collu|cheat|scam|criminal|guilty|illegal", re.I)


def edge(src, count, volume):
    return {"source": src, "target": T, "payment_count": count, "volume_stroops": volume, "operation_ids": [], "source_urls": [], "refs_truncated": False}


def result(edges=None, payments=10, payers=2, volume=100, self_pay=0, daily=None, fee_payers=None, funders=None, groups=None,
           coverage="complete", truncated=False):
    return {"data_quality": {"coverage": coverage, "partial_reasons": [] if coverage == "complete" else ["page limit reached"]},
            "observations": {"activity": {"payment_count": payments, "distinct_payers": payers, "volume_stroops": volume,
                                          "self_payments": self_pay,
                                          "daily": daily if daily is not None else [{"day": "2026-12-02", "payment_count": payments, "volume_stroops": volume, "distinct_payers": payers}]}},
            "relationships": {"edges": edges if edges is not None else [edge(A, payments - 1, volume - 10), edge(B, 1, 10)],
                              "edges_truncated": truncated, "fee_payers": fee_payers or [], "funders": funders or [], "funder_groups": groups or {}}}


def ids(r):
    return [f["id"] for f in r["findings"]]


def by_id(r, i):
    return next(f for f in r["findings"] if f["id"] == i)


def test_top_payer_share_is_reported_and_flagged_at_the_threshold():
    r = generate_findings(result())   # 90 of 100 stroops from A
    f = by_id(r, "top_payer_share")
    assert f["flagged"] and f["values"]["share_percent"] == "90%" and "not necessarily a person" in f["text"]
    assert f["evidence"] and all(e.startswith(("relationships.", "observations.")) for e in f["evidence"])
    even = generate_findings(result(edges=[edge(A, 5, 50), edge(B, 5, 50)]))
    assert by_id(even, "top_payer_share")["flagged"] and by_id(even, "top_payer_share")["values"]["share_percent"] == "50%"  # exactly the threshold
    just_below = generate_findings(result(edges=[edge(A, 5, 49), edge(B, 5, 40)], volume=100))   # 49% of the volume
    assert not by_id(just_below, "top_payer_share")["flagged"] and by_id(just_below, "top_payer_share")["values"]["share_percent"] == "49%"
    spread = generate_findings(result(edges=[edge(A, 3, 34), edge(B, 3, 33), edge("GC", 4, 33)], payers=3))
    assert not by_id(spread, "top_payer_share")["flagged"]


def test_truncated_edges_give_no_share_claim():
    r = generate_findings(result(truncated=True))
    assert "top_payer_share" not in ids(r)


def test_self_payment_share_flag_and_zero_case():
    f = by_id(generate_findings(result(self_pay=3)), "self_payment_share")
    assert f["flagged"] and f["values"]["share_percent"] == "30%" and "sent from the target address itself" in f["text"]
    assert not by_id(generate_findings(result(self_pay=1)), "self_payment_share")["flagged"]
    z = by_id(generate_findings(result(self_pay=0)), "self_payment_share")
    assert not z["flagged"] and z["text"].startswith("None of the")


def test_fee_payer_and_funder_findings_only_when_observed():
    fee = [{"fee_account": "GFEE", "transaction_count": 4, "fee_charged_stroops": 400, "fee_bump_transactions": 4}]
    r = generate_findings(result(fee_payers=fee, funders=[{"account": A, "status": "observed"}, {"account": B, "status": "observed"}], groups={"GXX": 2}))
    assert by_id(r, "single_fee_payer")["flagged"] and "4 of them as fee-bump" in by_id(r, "single_fee_payer")["text"]
    assert by_id(r, "shared_funder")["values"] == {"funder": "GXX", "accounts_created": 2, "payers_with_observed_funder": 2}
    none = generate_findings(result(fee_payers=fee, payers=1))        # one payer: not "several"
    assert "single_fee_payer" not in ids(none)
    unknown = generate_findings(result(funders=[{"account": A, "status": "unknown", "reason": "x"}, {"account": B, "status": "unknown", "reason": "x"}]))
    assert "shared_funder" not in ids(unknown) and not any("unknown" in f["text"].lower() for f in unknown["findings"])


def test_busiest_day_finding_needs_two_days():
    one = generate_findings(result())
    assert "busiest_day_share" not in ids(one)
    d = [{"day": "2026-12-02", "payment_count": 8, "volume_stroops": 80, "distinct_payers": 1}, {"day": "2026-12-03", "payment_count": 2, "volume_stroops": 20, "distinct_payers": 1}]
    f = by_id(generate_findings(result(daily=d)), "busiest_day_share")
    assert f["flagged"] and f["values"]["busiest_day"] == "2026-12-02" and f["values"]["share_percent"] == "80%"


def test_cap_order_and_record_of_thresholds():
    fee = [{"fee_account": "GFEE", "transaction_count": 4, "fee_charged_stroops": 400, "fee_bump_transactions": 0}]
    d = [{"day": "2026-12-02", "payment_count": 9, "volume_stroops": 90, "distinct_payers": 2}, {"day": "2026-12-03", "payment_count": 1, "volume_stroops": 10, "distinct_payers": 1}]
    r = generate_findings(result(self_pay=5, fee_payers=fee, groups={"GXX": 2}, funders=[{"account": A, "status": "observed"}, {"account": B, "status": "observed"}], daily=d))
    assert len(r["findings"]) == MAX_FINDINGS
    flags = [f["flagged"] for f in r["findings"]]
    assert flags == sorted(flags, reverse=True)           # flagged first
    assert r["version"] == "1.0" and r["thresholds"]["high_top_payer_share"] == THRESHOLDS["high_top_payer_share"] and "policy choices" in r["thresholds"]["note"]
    assert any("not a fraud verdict" in l for l in r["limits"])


def test_unflagged_data_still_gives_at_least_three_findings_and_partial_coverage_is_noted():
    r = generate_findings(result(edges=[edge(A, 3, 34), edge(B, 3, 33), edge("GC", 4, 33)], payers=3, self_pay=0))
    assert len(r["findings"]) >= 3 and not any(f["flagged"] for f in r["findings"]) and r["coverage_note"] is None
    p = generate_findings(result(coverage="partial"))
    assert p["coverage"] == "partial" and "page limit reached" in p["coverage_note"] and "only what was collected" in p["coverage_note"]


def test_no_observations_no_findings():
    assert generate_findings(None)["findings"] == [] and generate_findings({})["findings"] == []
    assert generate_findings(result(payments=0, volume=0, edges=[]))["findings"] == []
    failed = generate_findings({"data_quality": {"coverage": "failed", "partial_reasons": ["boom"]}})
    assert failed["findings"] == [] and "failed" in failed["coverage_note"]


def test_wording_has_no_accusation_and_no_floats():
    fee = [{"fee_account": "GFEE", "transaction_count": 4, "fee_charged_stroops": 400, "fee_bump_transactions": 1}]
    d = [{"day": "2026-12-02", "payment_count": 9, "volume_stroops": 90, "distinct_payers": 2}, {"day": "2026-12-03", "payment_count": 1, "volume_stroops": 10, "distinct_payers": 1}]
    r = generate_findings(result(self_pay=5, fee_payers=fee, groups={"GXX": 2}, funders=[{"account": A, "status": "observed"}], daily=d))
    blob = json.dumps(r)
    assert not BANNED.search(blob), BANNED.search(blob)
    assert "float" not in blob and not re.search(r"\d\.\d+[,}\]]", re.sub(r'"[^"]*"', "", blob))
    for f in r["findings"]:
        assert f["text"] and f["evidence"] and f["id"] and "glossary" in f


def test_api_endpoint_and_evidence():
    c, aid = run()
    r = c.get(f"/analyses/{aid}/findings")
    assert r.status_code == 200 and r.json()["analysis_id"] == aid and len(r.json()["findings"]) >= 3
    ev = c.get(f"/analyses/{aid}/evidence").json()
    assert ev["key_findings"] == {k: v for k, v in r.json().items() if k != "analysis_id"} and ev["versions"]["findings"] == "1.0" and verify_evidence(ev)
    assert c.get("/analyses/nope/findings").status_code == 404
