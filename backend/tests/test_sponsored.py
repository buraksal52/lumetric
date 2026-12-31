from decimal import Decimal

from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import Observations, ScenarioParameters
from app.core.scenarios.result import ResultStatus
from app.core.scenarios.sponsored_fee import SponsorParameters, evaluate_sponsored
from app.schemas.analysis import Asset, Coverage

OBS = Observations(asset=Asset.native(), payment_count=3, unique_payers=2, volume_stroops=100_000_000)
SP = ScenarioParameters(lock_days=Decimal(7))
CP = CostParameters(base_fee_stroops_per_operation=100, annual_opportunity_rate=Decimal("0.05"))


def run(access, cp=CP, cov=Coverage.COMPLETE):
    return evaluate_sponsored(OBS, SP, cp, cov, SponsorParameters(sponsor_access=access))


def test_sponsor_pays_fees_and_alternative_is_reported():
    r = run(True)
    fees = 10 * 100
    assert r.sponsor_borne_fees_stroops == fees
    assert r.cost_without_sponsor_stroops == r.base.estimated_total_stroops
    assert r.actor_cost_stroops == r.cost_without_sponsor_stroops - fees
    assert r.status is ResultStatus.COMPLETE and r.validation_status == "unvalidated"


def test_no_sponsor_equals_alternative():
    r = run(False)
    assert r.actor_cost_stroops == r.cost_without_sponsor_stroops and r.sponsor_borne_fees_stroops == 0
    assert r.prerequisites[0].status == "not_available"


def test_unknown_access_reports_no_actor_cost_but_shows_alternative():
    r = run(None)
    assert r.status is ResultStatus.MISSING_INPUTS and "sponsor_access" in r.missing_inputs
    assert r.actor_cost_stroops is None and r.sponsor_borne_fees_stroops is None
    assert r.cost_without_sponsor_stroops is not None  # base is complete; clearly labeled alternative
    assert r.prerequisites[0].status == "missing"


def test_missing_base_inputs_give_no_numbers():
    r = run(True, cp=CostParameters())
    assert r.status is ResultStatus.MISSING_INPUTS
    assert r.actor_cost_stroops is None and r.cost_without_sponsor_stroops is None


def test_partial_data_status_is_carried():
    assert run(True, cov=Coverage.PARTIAL).status is ResultStatus.PARTIAL_DATA


def test_prerequisites_never_claim_verification_and_sponsor_cost_is_not_hidden():
    r = run(True)
    assert all(p.status != "verified" for p in r.prerequisites)
    assert any("still paid by someone" in w for w in r.warnings)


def test_fee_bump_overhead_is_disclosed_only_when_a_sponsor_is_assumed():
    assert any("Fee-bump overhead is not included" in w for w in run(True).warnings)
    assert not any("Fee-bump overhead" in w for w in run(False).warnings)
