import pytest

from app.core.decision import DecisionError, build_decision, normalize_policy
from app.core.evidence import _reject_floats, verify_evidence
from tests.test_evidence import run


def result(estimate=1_000_000, status="complete", coverage="complete", missing=None, conversion=None):
    return {"scenario": {"estimated_total_stroops": estimate, "status": status, "missing_inputs": missing or [],
                         "cost_parameters": {"conversion": conversion}},
            "data_quality": {"coverage": coverage}}


def card(reward, **kw):
    return build_decision(kw.pop("res", result()), reward, **kw)


def test_band_boundaries_use_the_policy_thresholds():
    # estimate 1_000_000 stroops = 0.1 XLM; reward 0.1 XLM -> ratio exactly 1
    assert card("0.1")["band"] == "within_policy" and card("0.1")["ratio"] == "1.000000"
    assert card("0.0999999")["band"] == "within_policy"
    assert card("0.1000001")["band"] == "caution"
    assert card("0.2")["band"] == "caution" and card("0.2")["ratio_percent"] == "50.00%"
    assert card("0.2000001")["band"] == "outside_policy"
    assert card("100")["band"] == "outside_policy"
    custom = {"acceptable_ratio": "2", "caution_ratio": "1"}
    assert card("0.1", policy=custom)["band"] == "caution" and card("0.05", policy=custom)["band"] == "within_policy"
    assert card("0.1", policy=custom)["policy"]["acceptable_ratio"] == "2"


def test_margin_ceiling_and_wording():
    c = card("0.3")   # reward 3_000_000, estimate 1_000_000
    assert c["net_margin_stroops"] == 2_000_000 and c["supported_reward_ceiling_stroops"] == 1_000_000
    assert "under the stated assumptions" in c["summary"].lower() and "not a fraud verdict" in c["summary"]
    assert "not a certain profit" in c["net_margin_statement"] and "larger" in c["net_margin_statement"]
    assert card("0.05")["net_margin_stroops"] == -500_000 and "smaller" in card("0.05")["net_margin_statement"]
    assert card("0.1")["net_margin_stroops"] == 0 and "equal to the" in card("0.1")["net_margin_statement"]
    assert card("1", policy={"acceptable_ratio": "0.4", "caution_ratio": "0.2"})["supported_reward_ceiling_stroops"] == 2_500_000
    assert any("reward size, not the fee level" in l for l in c["limits"]) and any("not a fraud verdict" in l for l in c["limits"])
    assert c["policy"]["kind"] == "example_policy" and "not a scientific limit" in c["policy"]["note"]


@pytest.mark.parametrize("kw,why", [
    (dict(reward="0"), "greater than zero"),
    (dict(reward="0.00000001"), "more than 7 decimals"),
    (dict(reward="1", res=result(estimate=None, status="missing_inputs", missing=["lock_days"])), "estimate is missing"),
    (dict(reward="1", res=result(status="partial_data")), "not complete"),
    (dict(reward="1", res=result(coverage="partial")), "data collection is partial"),
    (dict(reward="1", res={}), "no scenario"),
    (dict(reward="1", unit="USDC"), "No XLM-per-1-USDC rate"),
    (dict(reward="1", unit="USDC", rate="0.1"), "not a verified market price"),
    (dict(reward="1", res=result(conversion={"origin": "manual"})), "entered by hand"),
])
def test_cannot_decide_has_no_band_ratio_or_margin(kw, why):
    c = build_decision(kw.get("res", result()), kw["reward"], kw.get("unit", "XLM"), kw.get("rate"))
    assert c["band"] == "cannot_decide" and c["ratio"] is None and c["net_margin_stroops"] is None
    assert c["supported_reward_ceiling_stroops"] is None and any(why in r for r in c["reasons"]), c["reasons"]
    assert c["summary"].startswith("Cannot decide") and "No band is shown" in c["summary"]


def test_market_source_conversion_does_not_block():
    assert card("0.1", res=result(conversion={"origin": "market_source"}))["band"] == "within_policy"


def test_unit_is_case_insensitive_and_card_has_no_floats():
    c = card("0.1", reward_unit="xlm")
    assert c["band"] == "within_policy"
    _reject_floats(c)


@pytest.mark.parametrize("pol", [{"acceptable_ratio": "0"}, {"caution_ratio": "2"}, {"acceptable_ratio": "abc"}, {"acceptable_ratio": "5000"}])
def test_bad_policy_is_rejected(pol):
    with pytest.raises(DecisionError):
        normalize_policy(pol)


def test_api_stores_the_card_and_evidence_records_policy_and_inputs():
    c, aid = run()
    r = c.post(f"/analyses/{aid}/decision", json={"reward_amount": "0.01", "policy": {"acceptable_ratio": "1", "caution_ratio": "0.25"}})
    assert r.status_code == 200
    card_ = r.json()
    assert card_["band"] in {"within_policy", "caution", "outside_policy"} and card_["policy"]["caution_ratio"] == "0.25"
    assert c.get(f"/analyses/{aid}").json()["result"]["decision"] == card_
    ev = c.get(f"/analyses/{aid}/evidence").json()
    assert ev["decision_card"] == card_ and ev["decision_card"]["inputs"]["reward_amount"] == "0.01" and verify_evidence(ev)
    before = ev["integrity"]["hash"]
    c.post(f"/analyses/{aid}/decision", json={"reward_amount": "5"})
    assert c.get(f"/analyses/{aid}/evidence").json()["integrity"]["hash"] != before


def test_api_errors():
    c, aid = run()
    assert c.post("/analyses/nope/decision", json={"reward_amount": "1"}).status_code == 404
    assert c.post(f"/analyses/{aid}/decision", json={"reward_amount": "-1"}).status_code == 422
    assert c.post(f"/analyses/{aid}/decision", json={"reward_amount": "1.00000001"}).status_code == 422
    assert c.post(f"/analyses/{aid}/decision", json={"reward_amount": "1", "policy": {"acceptable_ratio": "0.1", "caution_ratio": "0.5"}}).status_code == 422
    assert c.post(f"/analyses/{aid}/decision", json={"reward_amount": "1", "extra": 1}).status_code == 422
    zero = c.post(f"/analyses/{aid}/decision", json={"reward_amount": "0"}).json()
    assert zero["band"] == "cannot_decide"
