from tests.test_api import BODY, client, make_fetch


def setup():
    c, _ = client(make_fetch())
    aid = c.post("/analyses", json=BODY).json()["id"]
    return c, aid


def test_comparison_uses_stored_observation_and_all_engines():
    c, aid = setup()
    r = c.post(f"/analyses/{aid}/plan-comparison", json={"sponsored": {"sponsor_access": True},
                                                          "new_account": {"base_reserve_stroops": 5000000, "lock_days": "7"},
                                                          "third_party": {}})
    assert r.status_code == 200
    j = r.json()
    assert [x["plan"] for x in j["rows"]] == ["controlled_target", "sponsored_fee", "new_account", "third_party_target"]
    assert j["not_evaluated"] == [] and j["lowest_among_compared"]["plan"] == "controlled_target"
    assert j["rows"][0]["observations"]["payment_count"] == 3 and "hypothetical" in j["observation_source"]


def test_missing_parameters_give_no_cost_and_unevaluated_engines_listed():
    c, aid = setup()
    j = c.post(f"/analyses/{aid}/plan-comparison", json={"new_account": {"lock_days": "7"}}).json()
    na = next(r for r in j["rows"] if r["plan"] == "new_account")
    assert na["cost_stroops"] is None and "base_reserve_stroops" in na["missing_inputs"]
    assert set(j["not_evaluated"]) == {"sponsored_fee", "third_party_target"}
    assert j["lowest_among_compared"] is None


def test_comparison_is_stored_and_in_evidence_hash_still_verifies():
    from app.core.evidence import verify_evidence
    c, aid = setup()
    ev0 = c.get(f"/analyses/{aid}/evidence").json()
    assert ev0["plan_comparison"] is None
    c.post(f"/analyses/{aid}/plan-comparison", json={"third_party": {}})
    ev1 = c.get(f"/analyses/{aid}/evidence").json()
    assert ev1["plan_comparison"]["rows"] and verify_evidence(ev1) and ev1["integrity"]["hash"] != ev0["integrity"]["hash"]
    assert c.get(f"/analyses/{aid}/evidence").json() == ev1   # deterministic


def test_deterministic_and_errors():
    c, aid = setup()
    a = c.post(f"/analyses/{aid}/plan-comparison", json={"third_party": {}}).json()
    b = c.post(f"/analyses/{aid}/plan-comparison", json={"third_party": {}}).json()
    assert a == b
    assert c.post("/analyses/nope/plan-comparison", json={}).status_code == 404
    assert c.post(f"/analyses/{aid}/plan-comparison", json={"bogus": 1}).status_code == 422
    c2, aid2 = (lambda cc: (cc, cc.post("/analyses", json=BODY).json()["id"]))(client(make_fetch(fail_payments="Horizon 404"))[0])
    assert c2.post(f"/analyses/{aid2}/plan-comparison", json={}).status_code == 409
