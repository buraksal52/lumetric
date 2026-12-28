import json
from pathlib import Path

from app.stellar.sac_transfers import sac_transfers_from_operation

FIX = json.loads((Path(__file__).parent / "fixtures" / "sac_transfer_op_27807263246921729.json").read_text())


def test_real_testnet_sac_transfer_is_parsed():
    r = sac_transfers_from_operation(FIX)
    assert r.unsupported == () and len(r.transfers) == 1
    t = r.transfers[0]
    assert t.transfer_id == "27807263246921729#0" and t.transaction_successful
    assert t.sender.startswith("CBX657PJ") and t.recipient == "GAWLAXVXRIA3TS2YNONN56P4RYFPIJLI6YHIRAWLKJYMYFLUB2DGY5DQ"
    assert t.asset.key == "USDC:GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
    assert t.amount_stroops == 30_000_000


def test_other_operation_types_are_unsupported_not_errors():
    r = sac_transfers_from_operation({"type": "payment", "id": "1"})
    assert r.transfers == () and "not supported" in r.unsupported[0]


def test_invoke_without_balance_changes_is_unsupported():
    r = sac_transfers_from_operation({"type": "invoke_host_function", "id": "2", "asset_balance_changes": []})
    assert r.transfers == () and "not interpreted" in r.unsupported[0]


def test_mint_and_malformed_entries_reported_and_transfer_kept():
    rec = json.loads(json.dumps(FIX))
    rec["asset_balance_changes"] = [dict(rec["asset_balance_changes"][0], type="mint"),
                                    rec["asset_balance_changes"][0],
                                    {"type": "transfer", "asset_type": "native", "from": "G", "amount": "1.0000000"}]
    r = sac_transfers_from_operation(rec)
    assert [t.transfer_id for t in r.transfers] == ["27807263246921729#1"]
    assert len(r.unsupported) == 2 and "'mint'" in r.unsupported[0] and "could not be read" in r.unsupported[1]


def test_failed_transaction_is_flagged_not_dropped():
    rec = dict(FIX, transaction_successful=False)
    assert sac_transfers_from_operation(rec).transfers[0].transaction_successful is False


def test_null_balance_changes_seen_live_are_unsupported():
    r = sac_transfers_from_operation({"type": "invoke_host_function", "id": "3", "asset_balance_changes": None})
    assert r.transfers == () and len(r.unsupported) == 1
