"""HACK-04: side-by-side rules. Different targets are allowed; setup differences block or warn."""
from tests.test_api import B, F, T
from tests.test_batch_comparison import make, setup


def sbs(c, a, b):
    r = c.post("/analyses/side-by-side", json={"left_id": a, "right_id": b})
    assert r.status_code == 200, r.text
    return r.json()


def codes(out):
    return {i["code"]: i["severity"] for i in out["issues"]}


def metric(out, key):
    return next(m for m in out["metrics"] if m["key"] == key)


def test_two_targets_with_the_same_setup_are_compared_and_the_rules_are_returned():
    c, _ = setup()
    out = sbs(c, make(c, T, decide=False), make(c, B, decide=False))
    assert out["observations_comparable"] and out["estimates_comparable"]
    assert "different_target" not in codes(out) and out["left"]["target"] != out["right"]["target"]
    assert metric(out, "payment_count")["comparable"] and metric(out, "payment_count")["direction"] in ("equal", "left_higher", "right_higher")
    assert {r["code"] for r in out["rules"]} >= {"different_period_length", "different_asset", "different_network"}
    assert any("not a proven minimum" in x for x in out["limits"])


def test_a_different_period_length_blocks_everything_and_states_no_difference():
    c, _ = setup()
    a = make(c, T, decide=False)
    b = make(c, B, decide=False, body_patch={"end": "2026-12-03T00:00:00Z"})
    out = sbs(c, a, b)
    assert codes(out)["different_period_length"] == "blocking"
    assert not out["observations_comparable"] and not out["estimates_comparable"]
    for m in out["metrics"]:
        assert not m["comparable"] and m["delta"] is None and m["direction"] is None and m["left"] is not None   # values still listed


def test_the_same_length_at_another_date_only_warns():
    c, _ = setup()
    out = sbs(c, make(c, T, decide=False), make(c, B, decide=False, body_patch={"start": "2026-12-01T00:00:00Z", "end": "2026-12-03T00:00:00Z"}))
    assert codes(out)["different_period_start"] == "warning" and out["observations_comparable"]


def test_different_parameters_block_only_the_estimates():
    c, _ = setup()
    out = sbs(c, make(c, T, decide=False), make(c, B, decide=False, body_patch={"scenario": {"lock_days": "30"}}))
    assert codes(out)["different_parameters"] == "blocking_estimates"
    assert out["observations_comparable"] and not out["estimates_comparable"]
    assert metric(out, "payment_count")["comparable"] and not metric(out, "estimated_total_stroops")["comparable"]
    assert out["parameter_differences"] and out["parameter_differences"][0]["name"].startswith("scenario.")


def test_labels_are_shown_and_the_same_address_is_pointed_to_the_period_comparison():
    c, _ = setup()
    a = make(c, T, decide=False, body_patch={"label": "synthetic demo data"})
    out = sbs(c, a, make(c, T, decide=False))
    assert codes(out)["data_label"] == "warning" and out["left"]["label"] == "synthetic demo data"
    assert codes(out)["same_target"] == "warning"


def test_other_network_or_asset_blocks_and_missing_analysis_is_404_and_period_compare_is_unchanged():
    c, _ = setup()
    a, b = make(c, T, decide=False), make(c, B, decide=False)
    assert c.post("/analyses/side-by-side", json={"left_id": a, "right_id": "nope"}).status_code == 404
    comp = c.post("/analyses/compare", json={"left_id": a, "right_id": b}).json()
    assert any(i["code"] == "different_target" and i["severity"] == "blocking" for i in comp["issues"])   # the period comparison still blocks other targets


def test_a_partial_side_gets_a_warning_and_no_direction():
    from app.core.side_by_side import build_side_by_side
    c, app = setup()
    a, b = make(c, T, decide=False), make(c, B, decide=False)
    ra, rb = app.state.repo.get(a), app.state.repo.get(b)
    rb.result["data_quality"]["coverage"] = "partial"
    out = build_side_by_side(ra, rb)
    assert codes(out).get("partial_coverage") == "warning"
    assert out["observations_comparable"] and all(m["direction"] is None for m in out["metrics"])   # values shown, no ordering stated
