from decimal import Decimal

import pytest

from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.result import evaluate_scenario
from app.core.sensitivity import run_sensitivity
from app.schemas.analysis import Asset, Coverage

OBS = Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000)


def base():
    return evaluate_scenario(OBS, ScenarioParameters(lock_days=Decimal(7)),
                             CostParameters(base_fee_stroops_per_operation=100, annual_opportunity_rate=Decimal("0.05")),
                             Coverage.COMPLETE)


def test_original_unchanged_and_new_result_is_separate():
    orig = base()
    snapshot = orig.model_dump()
    s = run_sensitivity(orig, {"base_fee_stroops_per_operation": 200})
    assert orig.model_dump() == snapshot and orig == base()               # original record untouched
    assert s.new is not orig and s.original_total_stroops == 64927
    assert s.new.estimated_total_stroops == 64927 + 1000 and s.delta_stroops == 1000
    assert s.new.observations == orig.observations and s.observations_unchanged
    assert s.scenario_version == orig.scenario_version and s.data_coverage == "complete"


def test_changed_and_unchanged_inputs_are_listed():
    s = run_sensitivity(base(), {"annual_opportunity_rate": Decimal("0.10"), "lock_days": Decimal(14)})
    assert {(c.name, c.group, c.before, c.after) for c in s.changed} == {
        ("lock_days", "scenario", "7", "14"), ("annual_opportunity_rate", "cost", "0.05", "0.10")}
    assert s.unchanged["base_fee_stroops_per_operation"] == "100" and "lock_days" not in s.unchanged
    assert s.delta_stroops > 0


def test_repeated_identical_input_is_deterministic_and_noop_is_reported():
    orig = base()
    a = run_sensitivity(orig, {"base_fee_stroops_per_operation": 150})
    b = run_sensitivity(orig, {"base_fee_stroops_per_operation": 150})
    assert a == b
    n = run_sensitivity(orig, {"base_fee_stroops_per_operation": 100})
    assert n.changed == () and n.delta_stroops == 0 and any("No effective change" in x for x in n.notes)


def test_unknown_parameter_and_invalid_value_rejected():
    with pytest.raises(ValueError, match="unknown parameter"):
        run_sensitivity(base(), {"nonsense": 1})
    with pytest.raises(ValueError):
        run_sensitivity(base(), {"base_fee_stroops_per_operation": -1})


def test_sensitivity_toward_missing_input_has_no_delta():
    s = run_sensitivity(base(), {"lock_days": None})
    assert s.new.estimated_total_stroops is None and s.delta_stroops is None and "lock_days" in s.new.missing_inputs
    assert any("Delta unavailable" in x for x in s.notes)


def test_wrong_scenario_version_refused():
    orig = base()
    old = orig.model_copy(update={"scenario_version": "0.0.1"})
    with pytest.raises(ValueError, match="scenario version"):
        run_sensitivity(old, {"lock_days": Decimal(1)})


# ---- HACK-05: every control of the assumption lab either moves the estimate or is reported as having no effect
LAB_CONTROLS = {"base_fee_stroops_per_operation": 200, "annual_opportunity_rate": Decimal("0.10"), "lock_days": Decimal(30),
                "other_nonrecoverable_stroops": 5_000_000, "external_service_stroops": 5_000_000,
                "account_acquisition_stroops_per_account": 10_000_000}


@pytest.mark.parametrize("name", list(LAB_CONTROLS))
def test_each_lab_control_changes_the_total_or_is_reported_as_no_effect(name):
    orig = base()
    s = run_sensitivity(orig, {name: LAB_CONTROLS[name]})
    moved = s.new.estimated_total_stroops != orig.estimated_total_stroops
    assert moved != (name in s.no_effect), (name, s.delta_stroops, s.no_effect)   # exactly one of the two, never silent
    assert [c.name for c in s.changed] == [name]


def test_a_value_equal_to_the_original_is_not_called_a_change_and_the_original_total_is_kept():
    orig = base()
    s = run_sensitivity(orig, {"base_fee_stroops_per_operation": 100})
    assert s.changed == () and s.no_effect == () and s.delta_stroops == 0


def test_a_what_if_does_not_change_the_stored_analysis_or_its_evidence_hash():
    from tests.test_batch_comparison import make, setup
    c, _ = setup()
    aid = make(c, decide=False)
    before_rec, before_ev = c.get(f"/analyses/{aid}").json(), c.get(f"/analyses/{aid}/evidence").json()
    r = c.post(f"/analyses/{aid}/sensitivity", json={"changes": {"lock_days": "30", "base_fee_stroops_per_operation": 500}})
    assert r.status_code == 200 and "no_effect" in r.json()
    assert c.get(f"/analyses/{aid}").json() == before_rec
    after_ev = c.get(f"/analyses/{aid}/evidence").json()
    assert after_ev["integrity"] == before_ev["integrity"] and after_ev == before_ev
