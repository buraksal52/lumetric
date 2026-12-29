from app.core.normalization import build_normalization
from tests.test_batch_comparison import make, setup
from tests.test_api import T


def res(est=1_000_000, vol=40_000_000, payers=2, asset="native", status="complete"):
    return {"scenario": {"estimated_total_stroops": est, "status": status},
            "observations": {"activity": {"volume_stroops": vol, "distinct_payers": payers, "asset": {"type": asset}}}}


def vals(r):
    return {i["id"]: i for i in build_normalization(r)["items"]}


def test_values_are_exact_with_round_half_up():
    v = vals(res())
    assert v["cost_per_xlm_volume"]["value"] == "250000.00" and v["cost_per_payer_account"]["value"] == "500000"   # 1,000,000 x 1e7 / 4e7 ; /2
    assert vals(res(est=3, vol=20_000_000, payers=2))["cost_per_payer_account"]["value"] == "2"      # 1.5 -> 2
    assert vals(res(est=1, vol=30_000_000))["cost_per_xlm_volume"]["value"] == "0.33"


def test_missing_zero_or_non_xlm_is_not_determinable_and_never_zero():
    assert all(i["value"] is None and "estimate is missing" in i["reason"] for i in build_normalization(res(est=None))["items"])
    assert all(i["value"] is None for i in build_normalization({})["items"])
    v = vals(res(vol=0)); assert v["cost_per_xlm_volume"]["value"] is None and v["cost_per_payer_account"]["value"] == "500000"
    v = vals(res(payers=0)); assert v["cost_per_payer_account"]["value"] is None and v["cost_per_xlm_volume"]["value"] is not None
    v = vals(res(asset="credit_alphanum4")); assert v["cost_per_xlm_volume"]["value"] is None and "not in XLM" in v["cost_per_xlm_volume"]["reason"]
    assert v["cost_per_payer_account"]["value"] == "500000"
    assert "partial_data" in build_normalization(res(status="partial_data"))["scenario_note"]
    assert not any("." in str(i["value"]) for i in build_normalization(res())["items"] if i["id"] == "cost_per_payer_account")


def test_api_and_batch_comparison_show_the_values():
    c, _ = setup()
    a, b = make(c, T, "1"), make(c, "GAYTWNZ5NKCNDCCAWU3US4JLIMRDHHEBPZEVRCHCA6HAV7BSL2MFNHQR", "2")
    n = c.get(f"/analyses/{a}/normalization").json()
    assert n["analysis_id"] == a and [i["id"] for i in n["items"]] == ["cost_per_xlm_volume", "cost_per_payer_account"] and n["items"][0]["value"]
    assert c.get("/analyses/nope/normalization").status_code == 404
    rk = c.post("/analyses/batch-comparison", json={"analysis_ids": [a, b]}).json()["groups"][0]["ranking"]
    assert all(e["cost_per_xlm_volume"] and e["cost_per_payer_account"] for e in rk)
