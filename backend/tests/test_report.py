from fastapi.testclient import TestClient

from app.core.questions import generate_questions
from app.main import create_app
from app.storage.repository import InMemoryRepository
from tests.test_api import A, B, BASE, BODY, F, RECORDS, T, make_fetch, op


def make(records=None, fail=None):
    return lambda: make_fetch(records or RECORDS, fail_payments=fail)


def client(fetch_for):
    """fetch_for: list of fetch factories used in order, one per analysis."""
    it = iter(fetch_for)
    app = create_app(repo=InMemoryRepository(), fetch_factory=lambda n: (next(it)(), BASE))
    return TestClient(app)


def post(c, **over):
    return c.post("/analyses", json={**BODY, **over}).json()["id"]


def cmp(c, a, b):
    return c.post("/analyses/compare", json={"left_id": a, "right_id": b}).json()


def issue_codes(r):
    return {i["code"] for i in r["issues"]}


def test_compatible_periods_show_deltas():
    c = client([make(), make()])
    a = post(c)
    b = post(c, start="2026-12-02T00:00:00Z", end="2026-12-04T00:00:00Z")
    r = cmp(c, a, b)
    assert r["observations_comparable"] and r["estimates_comparable"]
    assert r["metrics"]["payment_count"] == {"left": 3, "right": 3, "delta": 0}
    assert "overlapping_periods" in issue_codes(r) and r["parameter_differences"] == []


def test_different_period_length_parameters_and_asset_are_warned():
    c = client([make(), make(), make()])
    a = post(c)
    b = post(c, end="2026-12-03T12:00:00Z", scenario={"lock_days": "14"})
    r = cmp(c, a, b)
    assert {"different_period_length", "different_parameters"} <= issue_codes(r)
    assert not r["estimates_comparable"] and r["observations_comparable"]
    assert [d["name"] for d in r["parameter_differences"]] == ["scenario.lock_days"]
    assert r["metrics"]["payment_count"]["delta"] == -1 and r["metrics"]["estimated_total_stroops"]["delta"] is not None
    iss = "GAYTWNZ5NKCNDCCAWU3US4JLIMRDHHEBPZEVRCHCA6HAV7BSL2MFNHQR"
    other = post(c, asset={"type": "credit_alphanum4", "code": "USDC", "issuer": iss})
    r = cmp(c, a, other)
    assert "different_asset" in issue_codes(r) and not r["observations_comparable"]


def test_different_scenario_version_blocks_estimate_comparison():
    c = client([make(), make()])
    a, b = post(c), post(c)
    repo = c.app.state.repo
    repo._rows[b].result["scenario"]["scenario_version"] = "0.0.9"
    r = cmp(c, a, b)
    assert "different_scenario_version" in issue_codes(r) and not r["estimates_comparable"] and r["observations_comparable"]


def test_failed_partial_and_missing_inputs_are_flagged():
    c = client([make(), make(fail="HTTP 503"), make()])
    a, f = post(c), post(c)
    r = cmp(c, a, f)
    assert "right_failed" in issue_codes(r) and not r["observations_comparable"] and not r["estimates_comparable"]
    m = post(c, scenario={})
    r = cmp(c, a, m)
    assert {"right_not_complete", "missing_estimate"} <= issue_codes(r) and r["metrics"]["estimated_total_stroops"]["delta"] is None
    assert c.post("/analyses/compare", json={"left_id": a, "right_id": "nope"}).status_code == 404


def test_questions_from_observations_are_neutral_and_evidence_based():
    c = client([make()])
    a = post(c)
    qs = c.get(f"/analyses/{a}/questions").json()["questions"]
    ids = {q["id"] for q in qs}
    assert "payer_independence" in ids and "shared_funder" in ids          # both payers created by the same funder F
    banned = ("fraud", "fake", "suspicious", "cheat", "scam", "manipulat", "wash")
    for q in qs:
        assert q["observation"] and q["evidence"] and "?" in q["question"]
        assert not any(w in (q["question"] + q["observation"]).lower() for w in banned)
    pay = next(q for q in qs if q["id"] == "payer_independence")
    assert "3 payments came from 2 distinct payer" in pay["observation"]
    assert c.get("/analyses/nope/questions").status_code == 404


def test_unknown_observations_do_not_generate_questions():
    # no relationship data at all -> only the payer question; no funder / fee-payer questions invented
    res = {"data_quality": {"coverage": "complete", "partial_reasons": []},
           "observations": {"activity": {"payment_count": 4, "distinct_payers": 2, "volume_stroops": 10, "self_payments": 0}}}
    assert [q["id"] for q in generate_questions(res)] == ["payer_independence"]
    # unknown funders: a data request, never a claim about a shared funder
    res["relationships"] = {"edges": [], "funders": [{"status": "unknown"}, {"status": "unknown"}], "funder_groups": {}, "fee_payers": []}
    assert {q["id"] for q in generate_questions(res)} == {"payer_independence", "unknown_funders"}
    # no payments, failed or missing result -> nothing about payers
    assert generate_questions(None) == [] and generate_questions({"data_quality": {"coverage": "failed", "partial_reasons": ["x"]}})[0]["id"] == "data_completeness"
    res0 = {"observations": {"activity": {"payment_count": 0, "distinct_payers": 0, "volume_stroops": 0, "self_payments": 0}}}
    assert generate_questions(res0) == []


def test_partial_coverage_adds_data_question():
    c = client([lambda: make_fetch(RECORDS, fail_after_first=True)])
    a = post(c)
    ids = [q["id"] for q in c.get(f"/analyses/{a}/questions").json()["questions"]]
    assert ids[0] == "data_completeness"
