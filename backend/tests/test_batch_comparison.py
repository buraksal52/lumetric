import pytest
from fastapi.testclient import TestClient

from app.core.batch_comparison import build_batch_comparison
from app.core.evidence import verify_evidence
from app.main import create_app
from app.storage.repository import InMemoryRepository
import re

from tests.test_api import A, B, BASE, BODY, F, RECORDS, T, make_fetch


def fetch_any_target_factory(network):
    """One fresh fetch per analysis: the shared fixture payments served as payments TO the target named in the URL."""
    inner = {}

    def fetch(url):
        m = re.search(r"/accounts/(\w+)/payments", url)
        if m and "t" not in inner:
            inner["t"] = make_fetch([{**r, "to": m.group(1)} for r in RECORDS])
        return (inner.get("t") or make_fetch())(url)
    return fetch, BASE


def setup():
    app = create_app(repo=InMemoryRepository(), fetch_factory=fetch_any_target_factory)
    return TestClient(app), app


def make(c, target=T, reward="1", body_patch=None, decide=True, policy=None):
    body = {**BODY, "target": target, **(body_patch or {})}
    aid = c.post("/analyses", json=body).json()["id"]
    if decide:
        c.post(f"/analyses/{aid}/decision", json={"reward_amount": reward, **({"policy": policy} if policy else {})})
    return aid


def batch(c, ids):
    return c.post("/analyses/batch-comparison", json={"analysis_ids": ids})


def test_compatible_analyses_are_ranked_by_reward_to_estimate_descending():
    c, _ = setup()
    lo, hi, mid = make(c, T, "0.5"), make(c, B, "5"), make(c, F, "1")
    r = batch(c, [lo, hi, mid])
    assert r.status_code == 200
    d = r.json()
    assert len(d["groups"]) == 1 and d["not_ranked"] == []
    rk = d["groups"][0]["ranking"]
    assert [e["analysis_id"] for e in rk] == [hi, mid, lo] and [e["rank"] for e in rk] == [1, 2, 3]
    est = rk[0]["estimate_stroops"]
    assert rk[0]["reward_xlm_stroops"] == 50_000_000 and rk[0]["reward_to_estimate"] == f"{50_000_000 / est:.6f}"
    assert d["groups"][0]["basis"]["network"] == "testnet" and d["groups"][0]["basis"]["asset"] == "native"
    assert any("not a fraud verdict" in l for l in d["limits"]) and "not ranked against each other" in d["note"]


def test_equal_ratios_share_a_rank():
    c, _ = setup()
    ids = [make(c, A, "1"), make(c, B, "1"), make(c, F, "2")]
    rk = batch(c, ids).json()["groups"][0]["ranking"]
    assert [e["rank"] for e in rk] == [1, 2, 2]


def test_incompatible_analyses_are_never_ranked_together():
    c, _ = setup()
    a, b = make(c, A, "1"), make(c, B, "2")
    longer = make(c, F, "9", {"end": "2026-12-06T00:00:00Z"})                      # different period length
    other_params = make(c, F, "9", {"scenario": {"lock_days": "30"}})              # different scenario parameters
    other_policy = make(c, F, "9", policy={"acceptable_ratio": "2", "caution_ratio": "1"})   # different policy
    d = batch(c, [a, b, longer, other_params, other_policy]).json()
    assert len(d["groups"]) == 1 and {e["analysis_id"] for e in d["groups"][0]["ranking"]} == {a, b}
    nr = {e["analysis_id"]: e["reason"] for e in d["not_ranked"]}
    assert set(nr) == {longer, other_params, other_policy} and all("nothing to rank it against" in v for v in nr.values())


def test_two_separate_groups_stay_separate():
    c, _ = setup()
    g1 = [make(c, A, "1"), make(c, B, "3")]
    g2 = [make(c, A, "1", {"end": "2026-12-06T00:00:00Z"}), make(c, B, "2", {"end": "2026-12-06T00:00:00Z"})]
    d = batch(c, g1 + g2).json()
    assert len(d["groups"]) == 2 and d["not_ranked"] == []
    assert {frozenset(e["analysis_id"] for e in g["ranking"]) for g in d["groups"]} == {frozenset(g1), frozenset(g2)}


def test_unusable_analyses_are_listed_with_a_reason_not_ranked():
    c, _ = setup()
    ok1, ok2 = make(c, A, "1"), make(c, B, "2")
    no_card = make(c, F, decide=False)
    partial = make(c, F, "1", {"costs": {"base_fee_stroops_per_operation": 100}})   # missing inputs -> partial analysis
    cannot = make(c, F, decide=False)
    c.post(f"/analyses/{cannot}/decision", json={"reward_amount": "1", "reward_unit": "USDC"})   # no rate -> cannot decide
    d = batch(c, [ok1, ok2, no_card, partial, cannot]).json()
    nr = {e["analysis_id"]: e["reason"] for e in d["not_ranked"]}
    assert "No decision card" in nr[no_card] and "partial, not complete" in nr[partial] and "cannot decide" in nr[cannot]
    assert len(d["groups"][0]["ranking"]) == 2


def test_different_network_asset_do_not_group():
    c, _ = setup()
    ok1, ok2 = make(c, A, "1"), make(c, B, "2")
    recs = [c.app.state.repo.get(i) for i in (ok1, ok2)]
    recs[1].request["network"] = "public"
    d = build_batch_comparison(recs)
    assert d["groups"] == [] and len(d["not_ranked"]) == 2


def test_validation_and_errors():
    c, _ = setup()
    a = make(c, A, "1")
    assert batch(c, [a]).status_code == 422                       # too few
    assert batch(c, [a, a]).status_code == 422                    # duplicate
    assert batch(c, [a, "nope"]).status_code == 404
    assert c.post("/analyses/batch-comparison", json={"analysis_ids": [a, a], "x": 1}).status_code == 422
    with pytest.raises(ValueError):
        build_batch_comparison([])


def test_batch_is_read_only_and_evidence_unchanged():
    c, _ = setup()
    a, b = make(c, A, "1"), make(c, B, "2")
    before = c.get(f"/analyses/{a}/evidence").json()
    batch(c, [a, b])
    after = c.get(f"/analyses/{a}/evidence").json()
    assert before == after and verify_evidence(after)
