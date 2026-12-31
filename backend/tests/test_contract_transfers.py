import json
from datetime import datetime, timezone
from pathlib import Path

from app.core.collector import collect_payments
from app.core.contract_transfers import build_contract_transfers
from app.schemas.analysis import AnalysisRequest, Asset, AssetType, Coverage, Network, Period
from tests.test_collector import pager

FIX = json.loads((Path(__file__).parent / "fixtures" / "sac_transfer_op_27807263246921729.json").read_text())
TARGET = FIX["asset_balance_changes"][0]["to"]
ISS = FIX["asset_balance_changes"][0]["asset_issuer"]
USDC = Asset(type=AssetType.ALPHANUM4, code="USDC", issuer=ISS)
UTC = timezone.utc


def req(asset=USDC):
    return AnalysisRequest(network=Network.TESTNET, target=TARGET, asset=asset,
                           period=Period(start=datetime(2026, 12, 27, tzinfo=UTC), end=datetime(2026, 12, 28, tzinfo=UTC)))


def run(records, asset=USDC):
    fetch, _ = pager([records])
    return collect_payments(req(asset), "u0", fetch)


def test_sac_transfer_to_target_is_observed_but_not_counted_as_a_payment():
    col = run([FIX])
    assert col.payments == [] and col.outgoing == [] and len(col.contract_transfers) == 1
    out = build_contract_transfers(col, TARGET, Coverage.COMPLETE)
    assert out["counted_as_payments"] is False and out["status"] == "complete"
    assert (out["transfers_to_target"], out["transfers_from_target"], out["to_target_total_stroops"]) == (1, 0, 30_000_000)
    assert out["transfers"][0]["source_url"] and out["not_interpreted_operations"] == 0
    assert any("invoke_host_function" in u for u in col.quality.unsupported)   # still reported as not counted


def test_other_asset_failed_transaction_unrelated_and_out_of_period_are_not_listed():
    assert run([FIX], Asset.native()).contract_transfers == []
    assert run([dict(FIX, transaction_successful=False)]).contract_transfers == []
    other = json.loads(json.dumps(FIX)); other["asset_balance_changes"][0]["to"] = "G" + "A" * 55
    col = run([other])
    assert col.contract_transfers == [] and col.contract_unsupported == 1
    assert run([dict(FIX, created_at="2026-12-28T00:00:00Z")]).contract_transfers == []


def test_partial_coverage_is_stated_and_no_balance_changes_is_counted_as_not_interpreted():
    col = run([dict(FIX, asset_balance_changes=None)])
    out = build_contract_transfers(col, TARGET, Coverage.PARTIAL)
    assert out["status"] == "partial" and out["reason"] and out["not_interpreted_operations"] == 1 and out["transfers"] == []


def test_transfer_from_target_is_counted_separately():
    sent = json.loads(json.dumps(FIX)); ch = sent["asset_balance_changes"][0]; ch["from"], ch["to"] = TARGET, "G" + "B" * 55
    out = build_contract_transfers(run([sent]), TARGET, Coverage.COMPLETE)
    assert (out["transfers_to_target"], out["transfers_from_target"], out["from_target_total_stroops"]) == (0, 1, 30_000_000)


def test_stored_in_analysis_result_and_evidence():
    from tests.test_evidence import run as run_api
    c, aid = run_api()
    ev = c.get(f"/analyses/{aid}/evidence").json()
    assert ev["contract_transfers"]["counted_as_payments"] is False and ev["contract_transfers"]["transfers_to_target"] == 0
