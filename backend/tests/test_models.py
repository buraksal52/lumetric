from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.schemas.analysis import (AnalysisRequest, Asset, AssetType, Coverage, DataQuality, Network,
                                  PaymentOperation, Period, format_stroops, parse_amount_stroops)

G1 = "GAIPQXYCAOKKK6LADPYJ34SIIZX3B35IJUFBZJZ2QUWVM6JQOTFC6MLE"
G2 = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
UTC = timezone.utc
T0 = datetime(2026, 12, 1, tzinfo=UTC)
T1 = datetime(2026, 12, 2, tzinfo=UTC)


def test_period_half_open_boundaries():
    p = Period(start=T0, end=T1)
    assert p.contains(T0)
    assert p.contains(T1 - timedelta(microseconds=1))
    assert not p.contains(T1)
    assert not p.contains(T0 - timedelta(microseconds=1))


def test_period_rejects_naive_and_bad_order():
    with pytest.raises(ValidationError):
        Period(start=datetime(2026, 12, 1), end=T1)
    with pytest.raises(ValidationError):
        Period(start=T1, end=T0)
    with pytest.raises(ValidationError):
        Period(start=T0, end=T0)


def test_period_normalizes_offset_to_utc():
    plus3 = timezone(timedelta(hours=3))
    p = Period(start=datetime(2026, 12, 1, 3, tzinfo=plus3), end=T1)
    assert p.start == T0 and p.start.utcoffset() == timedelta(0)


def test_asset_native_and_issued():
    assert Asset.native().key == "native"
    a = Asset.issued("USDC", G2)
    assert a.type is AssetType.ALPHANUM4 and a.key == f"USDC:{G2}"
    assert Asset.issued("LONGCODE12", G2).type is AssetType.ALPHANUM12
    assert Asset.issued("USDC", G1).key != a.key  # same code, different issuer


@pytest.mark.parametrize("kw", [
    dict(type=AssetType.NATIVE, code="X"),
    dict(type=AssetType.ALPHANUM4, code="USDC"),                       # missing issuer
    dict(type=AssetType.ALPHANUM4, code="TOOLONG", issuer=G2),
    dict(type=AssetType.ALPHANUM12, code="USDC", issuer=G2),
    dict(type=AssetType.ALPHANUM4, code="US-C", issuer=G2),
    dict(type=AssetType.ALPHANUM4, code="USDC", issuer="notanaddress"),
])
def test_asset_invalid(kw):
    with pytest.raises(ValidationError):
        Asset(**kw)


def test_request_validates_target_and_network():
    r = AnalysisRequest(network=Network.TESTNET, target=G1, period=Period(start=T0, end=T1), asset=Asset.native())
    assert r.network is Network.TESTNET
    with pytest.raises(ValidationError):
        AnalysisRequest(network=Network.TESTNET, target="bad", period=Period(start=T0, end=T1), asset=Asset.native())
    with pytest.raises(ValidationError):
        AnalysisRequest(network="mainnet", target=G1, period=Period(start=T0, end=T1), asset=Asset.native())


def test_amount_precision_is_exact():
    assert parse_amount_stroops("0.0000001") == 1
    assert parse_amount_stroops("922337203685.4775807") == 9223372036854775807
    assert parse_amount_stroops("10") == 10**8
    assert format_stroops(1) == "0.0000001"
    assert format_stroops(parse_amount_stroops("3.0000000")) == "3.0000000"
    for bad in ("0.00000001", "-1", "abc", "NaN", "Infinity"):
        with pytest.raises(ValueError):
            parse_amount_stroops(bad)


HORIZON_USDC = {
    "id": "27807185937395713", "transaction_successful": True, "type": "payment",
    "created_at": "2026-12-27T18:18:05Z", "transaction_hash": "b2991748dd2cbc550081351d21c442f6a0e964a7d6ab59d4db448304428e5a7d",
    "asset_type": "credit_alphanum4", "asset_code": "USDC", "asset_issuer": G2, "from": G1, "to": G2,
    "amount": "0.0100001", "_links": {"self": {"href": "https://horizon-testnet.stellar.org/operations/27807185937395713"}},
}


def test_payment_from_horizon_issued_and_unknowns():
    op = PaymentOperation.from_horizon(HORIZON_USDC)
    assert op.asset.key == f"USDC:{G2}" and op.amount_stroops == 100001 and op.amount == "0.0100001"
    assert op.created_at.tzinfo is not None and op.payer == G1
    assert op.fee_account is None and "fee_account" in op.unknown_fields  # unknown stays unknown


def test_payment_from_horizon_native_and_failed_flag():
    rec = {**HORIZON_USDC, "asset_type": "native", "transaction_successful": False}
    rec.pop("asset_code"); rec.pop("asset_issuer")
    op = PaymentOperation.from_horizon(rec)
    assert op.asset.key == "native" and op.transaction_successful is False


def test_payment_rejects_other_operation_types_and_bad_data():
    with pytest.raises(ValueError):
        PaymentOperation.from_horizon({**HORIZON_USDC, "type": "create_account"})
    with pytest.raises(ValueError):
        PaymentOperation.from_horizon({**HORIZON_USDC, "amount": "1.00000001"})


def test_data_quality_requires_reason_when_not_complete():
    DataQuality(source="horizon", coverage=Coverage.COMPLETE, pages_fetched=1, records_seen=0)
    with pytest.raises(ValidationError):
        DataQuality(source="horizon", coverage=Coverage.PARTIAL, pages_fetched=1, records_seen=0)
    q = DataQuality(source="horizon", coverage=Coverage.PARTIAL, pages_fetched=2, records_seen=400,
                    partial_reasons=("page cap reached",), unknown_fields=("fee_account",))
    assert q.coverage is Coverage.PARTIAL
