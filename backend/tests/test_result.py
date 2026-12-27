from decimal import Decimal

import pytest

from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.result import ResultStatus, evaluate_scenario
from app.schemas.analysis import Asset, Coverage

OBS = Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000)
FULL_P = ScenarioParameters(lock_days=Decimal(7))
FULL_C = CostParameters(base_fee_stroops_per_operation=100, annual_opportunity_rate=Decimal("0.05"))


def test_complete_inputs_give_complete_result_with_separated_assumptions():
    r = evaluate_scenario(OBS, FULL_P, FULL_C, Coverage.COMPLETE)
    assert r.status is ResultStatus.COMPLETE and r.estimated_total_stroops == 64927 == r.costs.total_stroops
    assert r.missing_inputs == () and r.unit == "XLM"
    names = {a.name for a in r.assumptions}
    assert {"controls_target", "other_nonrecoverable_assumed_zero", "external_service_assumed_zero"} <= names
    assert r.observations.payment_count == 3                                  # observation separate from assumptions
    assert "not a proven minimum" in r.statement and r.feasibility_validated is False
    assert any("feasibility is unverified" in w for w in r.warnings)


@pytest.mark.parametrize("pp,cc,expected", [
    (ScenarioParameters(), FULL_C, {"lock_days"}),
    (FULL_P, CostParameters(), {"base_fee_stroops_per_operation", "annual_opportunity_rate"}),
    (ScenarioParameters(), CostParameters(), {"lock_days", "base_fee_stroops_per_operation", "annual_opportunity_rate"}),
])
def test_missing_critical_parameters_never_give_a_total(pp, cc, expected):
    r = evaluate_scenario(OBS, pp, cc, Coverage.COMPLETE)
    assert r.status is ResultStatus.MISSING_INPUTS and r.estimated_total_stroops is None
    assert set(r.missing_inputs) == expected
    assert any("no complete estimate" in w for w in r.warnings)


def test_issued_asset_missing_trustline_and_conversion_reported_once_each():
    obs = Observations(asset=Asset.issued("USDC", "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"),
                       payment_count=2, unique_payers=1, volume_stroops=10)
    r = evaluate_scenario(obs, FULL_P, FULL_C, Coverage.COMPLETE)
    assert r.status is ResultStatus.MISSING_INPUTS and r.missing_inputs == ("payers_needing_trustline", "conversion")


def test_partial_data_is_not_presented_as_complete_and_failed_data_is_refused():
    r = evaluate_scenario(OBS, FULL_P, FULL_C, Coverage.PARTIAL)
    assert r.status is ResultStatus.PARTIAL_DATA and r.estimated_total_stroops == 64927
    assert any("partial data collection" in w for w in r.warnings)
    with pytest.raises(ValueError):
        evaluate_scenario(OBS, FULL_P, FULL_C, Coverage.FAILED)


def test_result_is_deterministic():
    assert evaluate_scenario(OBS, FULL_P, FULL_C, Coverage.COMPLETE) == evaluate_scenario(OBS, FULL_P, FULL_C, Coverage.COMPLETE)
