from tests.test_api import BODY, client, make_fetch
from app.core.trace import build_trace


def evidence(body=BODY, fetch=None):
    c, _ = client(fetch or make_fetch())
    aid = c.post("/analyses", json=body).json()["id"]
    return c.get(f"/analyses/{aid}/evidence").json()


def test_totals_trace_to_components_and_steps():
    t = evidence()["calculation_trace"]
    rec = t["reconciliation"]
    assert rec["components_sum_equals_total"] is True and rec["step_fees_equal_fee_component"] is True
    assert t["all_steps_hypothetical"] is True
    assert sum(s["operation_count"] for s in t["steps"]) == int(t["components"][0]["inputs"]["total_operations"])
    fees = next(c for c in t["components"] if c["name"] == "transaction_fees")
    assert fees["uses_step_indexes"] == [s["index"] for s in t["steps"]]
    assert "payers_hold_fee_xlm" in fees["uses_assumptions"]
    opp = next(c for c in t["components"] if c["name"] == "capital_opportunity_cost")
    assert opp["formula"] and opp["inputs"] and opp["intermediate"] and opp["unit"] == "XLM"
    assert [t["steps"][i - 1]["kind"] for i in opp["uses_step_indexes"]] == ["funding"]


def test_zero_assumptions_are_listed_not_hidden():
    t = evidence()["calculation_trace"]
    states = {u["input"]: u["state"] for u in t["unknown_inputs"]}
    assert states["other_nonrecoverable"].startswith("not provided") and states["external_service"].startswith("not provided")


def test_missing_input_shows_unknown_not_zero():
    body = dict(BODY, costs={"annual_opportunity_rate": "0.05"})  # no fee
    t = evidence(body)["calculation_trace"]
    assert t["status"] == "missing_inputs" and t["reconciliation"]["reported_total"] is None
    fees = next(c for c in t["components"] if c["name"] == "transaction_fees")
    assert fees["amount"] is None and fees["status"] == "unknown" and fees["missing_inputs"]
    assert all(s["fee_stroops"] is None for s in t["steps"])
    assert {"input": "base_fee_stroops_per_operation", "state": "missing", "effect": "no total is reported"} in t["unknown_inputs"]
    assert t["reconciliation"]["components_sum_equals_total"] is None


def test_observed_and_estimated_fees_are_separate_and_not_like_for_like():
    fc = evidence()["calculation_trace"]["fee_comparison"]
    assert fc["observed"]["fee_charged_stroops"] == 300 and fc["observed"]["complete"] is True   # 3 txs x 100 in the fake source
    assert fc["scenario_estimated"]["fee_stroops"] != fc["observed"]["fee_charged_stroops"]
    assert fc["like_for_like"] is False and "different operations" in fc["note"]


def test_observed_fees_incomplete_when_lookup_fails():
    base = make_fetch()
    from app.stellar.horizon_client import HorizonError

    def fetch(url):
        if "/transactions/tx3" in url:
            raise HorizonError("boom")
        return base(url)
    fc = evidence(fetch=fetch)["calculation_trace"]["fee_comparison"]
    assert fc["observed"]["complete"] is False and fc["observed"]["transactions_with_known_fee"] == 2


def test_no_scenario_gives_no_trace():
    assert build_trace(None, None) is None
