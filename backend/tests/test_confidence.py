import json

import pytest

from app.core.confidence import LEVELS, STATEMENT, derive_confidence
from app.core.evidence import verify_evidence
from tests.test_evidence import run


def res(coverage="complete", status="complete", estimate=1000, missing=None, feasible=True, other=0, external=0, acquisition=0, conversion=None):
    return {"data_quality": {"coverage": coverage},
            "scenario": {"status": status, "estimated_total_stroops": estimate, "missing_inputs": missing or [], "feasibility_validated": feasible,
                         "cost_parameters": {"other_nonrecoverable_stroops": other, "external_service_stroops": external, "account_acquisition_stroops_per_account": acquisition, "conversion": conversion}}}


def label(r):
    return derive_confidence(r)["label"]


@pytest.mark.parametrize("kw,expected,code", [
    ({}, "High", None),
    ({"coverage": "partial"}, "Medium", "data_partial"),
    ({"coverage": "failed"}, "Low", "data_failed"),
    ({"status": "partial_data"}, "Medium", "scenario_not_complete"),
    ({"estimate": None, "status": "missing_inputs", "missing": ["lock_days"]}, "Low", "estimate_missing"),
    ({"feasible": False}, "Medium", "feasibility_not_validated"),
    ({"feasible": None}, "Medium", "feasibility_not_validated"),
    ({"other": None}, "Medium", "assumed_parameters"),
    ({"other": None, "external": None}, "Medium", "assumed_parameters"),
    ({"conversion": {"origin": "manual"}}, "Medium", "conversion_by_hand"),
    ({"conversion": {"origin": "market_source"}}, "High", None),
    ({"acquisition": None}, "Medium", "assumed_parameters"),
    ({"other": None, "external": None, "acquisition": None}, "Medium", "assumed_parameters"),
    ({"other": None, "external": None, "conversion": {"origin": "manual"}}, "Medium", "assumed_parameters"),
    ({"other": None, "external": None, "acquisition": None, "conversion": {"origin": "manual"}}, "Low", "many_assumed_parameters"),
    ({"coverage": "partial", "feasible": False, "other": None}, "Medium", "data_partial"),
    ({"coverage": "failed", "feasible": False}, "Low", "data_failed"),
])
def test_label_table(kw, expected, code):
    out = derive_confidence(res(**kw))
    assert out["label"] == expected, out
    assert out["support"] == {"High": "Strong", "Medium": "Moderate", "Low": "Limited"}[expected]   # display name of the same level
    codes = [r["code"] for r in out["reasons"]]
    if code:
        assert code in codes
    else:
        assert codes == []
    # every reason that lowered the label names the cap it applied
    assert all(r["caps_at"] in LEVELS[:2] and r["text"] for r in out["reasons"])


def test_partial_data_is_never_high_and_unvalidated_feasibility_caps_at_medium():
    for cov in ("partial", "failed"):
        assert label(res(coverage=cov)) != "High"
    assert label(res(feasible=False)) in ("Medium", "Low") and label(res(feasible=False)) != "High"
    assert label(res(coverage="partial", status="partial_data", feasible=False)) != "High"


def test_no_scenario_or_no_result():
    assert label({}) == "Low" and label(None) == "Low"
    assert derive_confidence({})["reasons"][0]["code"] == "no_scenario"
    assert label({"scenario": res()["scenario"]}) == "Medium"     # no data-quality record
    assert derive_confidence({"scenario": res()["scenario"]})["reasons"][0]["code"] == "no_data_quality"


def test_output_records_rules_factors_statement_and_has_no_floats():
    out = derive_confidence(res(other=None, conversion={"origin": "manual"}))
    assert out["version"] == "1.2" and out["rules"]["assumed_parameters_for_low"] == 4 and out["statement"] == STATEMENT
    assert out["factors"]["assumed_parameters"] == ["other_nonrecoverable", "conversion_rate"] and out["factors"]["conversion_origin"] == "manual"
    assert "not a probability of fraud" in out["statement"]
    json.dumps(out, allow_nan=False)
    assert not any(isinstance(v, float) for v in json.loads(json.dumps(out)).values())


def test_api_and_evidence():
    c, aid = run()
    r = c.get(f"/analyses/{aid}/confidence")
    assert r.status_code == 200 and r.json()["label"] in LEVELS and r.json()["analysis_id"] == aid
    ev = c.get(f"/analyses/{aid}/evidence").json()
    assert ev["confidence"] == {k: v for k, v in r.json().items() if k != "analysis_id"} and ev["versions"]["confidence"] == "1.2" and verify_evidence(ev)
    assert c.get("/analyses/nope/confidence").status_code == 404


def test_statement_says_what_the_label_is_not():
    for phrase in ("rule-based", "not a probability of fraud", "not a statistical confidence level", "not a guarantee"):
        assert phrase in STATEMENT
