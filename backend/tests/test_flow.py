from tests.test_api import BASE, BODY, client, make_fetch


def flow(body=BODY, fetch=None):
    c, _ = client(fetch or make_fetch())
    aid = c.post("/analyses", json=body).json()["id"]
    return c, aid, c.get(f"/analyses/{aid}/flow")


def test_observed_edges_have_sources_and_assumed_are_separate():
    _, _, r = flow()
    j = r.json()
    assert r.status_code == 200
    assert {e["kind"] for e in j["observed_edges"]} == {"observed"} and len(j["observed_edges"]) == 2
    assert all(e["source_urls"] and e["source_urls"][0].startswith(BASE + "/operations/") for e in j["observed_edges"])
    assert {e["kind"] for e in j["assumed_edges"]} == {"assumed"} and all(e["source_urls"] == [] for e in j["assumed_edges"])
    obs = {(e["source"], e["payment_count"], e["volume_stroops"]) for e in j["observed_edges"]}
    ret = {(e["target"], e["payment_count"], e["volume_stroops"]) for e in j["assumed_edges"]}
    assert obs == ret                                  # assumed returns mirror observed payments, direction reversed
    assert all(s["kind_label"] == "assumed" for s in j["assumed_steps"]) and "assumed" in j["labels"]
    assert j["coverage"]["edges_total"] == 2 and j["coverage"]["data_coverage"] == "complete"


def test_flow_available_when_scenario_inputs_are_missing():
    body = dict(BODY, scenario={})                     # lock_days missing: estimate unknown, plan steps and edges still shown as assumed
    _, _, r = flow(body)
    assert r.status_code == 200 and r.json()["assumed_steps"] and r.json()["observed_edges"]


def test_partial_data_is_visible_in_flow_coverage():
    _, _, r = flow(fetch=make_fetch(fail_after_first=True))
    c = r.json()["coverage"]
    assert c["data_coverage"] == "partial" and c["partial_reasons"]


def test_404_and_409():
    c, aid, _ = flow(fetch=make_fetch(fail_payments="Horizon 404"))
    assert c.get(f"/analyses/{aid}/flow").status_code == 409
    assert c.get("/analyses/nope/flow").status_code == 404
