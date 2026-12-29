from datetime import datetime, timezone

from app.core.collector import collect_payments
from app.schemas.analysis import AnalysisRequest, Asset, Coverage, Network, Period
from app.stellar.horizon_client import HorizonError

T = "GAIPQXYCAOKKK6LADPYJ34SIIZX3B35IJUFBZJZ2QUWVM6JQOTFC6MLE"
P1 = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
ISS = "GAYTWNZ5NKCNDCCAWU3US4JLIMRDHHEBPZEVRCHCA6HAV7BSL2MFNHQR"
UTC = timezone.utc
REQ = AnalysisRequest(network=Network.TESTNET, target=T, asset=Asset.native(),
                      period=Period(start=datetime(2026, 12, 2, tzinfo=UTC), end=datetime(2026, 12, 4, tzinfo=UTC)))


def rec(i, ts, to=T, frm=P1, typ="payment", ok=True, asset=("native", None, None), amount="1.0000000"):
    r = {"id": str(i), "type": typ, "created_at": ts, "transaction_successful": ok, "transaction_hash": "h" * 64,
         "asset_type": asset[0], "from": frm, "to": to, "amount": amount}
    if asset[1]:
        r["asset_code"], r["asset_issuer"] = asset[1], asset[2]
    return r


def pager(pages):
    """Controlled paginated source: page k links to page k+1; last page links to an empty page."""
    urls = [f"u{k}" for k in range(len(pages) + 1)]
    data = {urls[k]: {"_embedded": {"records": pages[k]}, "_links": {"next": {"href": urls[k + 1]}}} for k in range(len(pages))}
    data[urls[-1]] = {"_embedded": {"records": []}, "_links": {"next": {"href": urls[-1]}}}
    calls = []

    def fetch(u):
        calls.append(u)
        return data[u]
    return fetch, calls


def test_filters_period_status_asset_target_and_paginates():
    pages = [
        [rec(10, "2026-12-04T00:00:00Z"),                      # == end: excluded (half-open)
         rec(9, "2026-12-03T23:59:59Z"),                       # in
         rec(8, "2026-12-03T10:00:00Z", ok=False),             # failed tx
         rec(7, "2026-12-03T09:00:00Z", asset=("credit_alphanum4", "USDC", ISS))],  # other asset
        [rec(6, "2026-12-03T08:00:00Z", to=P1, frm=T),         # outgoing from target
         rec(5, "2026-12-03T07:00:00Z", typ="path_payment_strict_receive"),
         rec(4, "2026-12-02T00:00:00Z"),                       # == start: included
         rec(3, "2026-12-01T23:59:59Z")],                      # before start: stop
        [rec(2, "2026-12-01T00:00:00Z")],                      # must never be fetched
    ]
    fetch, calls = pager(pages)
    res = collect_payments(REQ, "u0", fetch)
    assert [p.operation_id for p in res.payments] == ["4", "9"]
    assert calls == ["u0", "u1"]                               # stopped at period start
    assert res.quality.coverage is Coverage.COMPLETE and res.quality.pages_fetched == 2
    assert res.excluded == {"after_period": 1, "failed_transaction": 1, "other_asset": 1, "before_period": 1}
    assert [o.operation_id for o in res.outgoing] == ["6"] and res.outgoing[0].recipient == P1   # DATA-10: no longer discarded
    assert res.quality.unsupported == ("path_payment_strict_receive: 1 operation(s) not counted",)


def test_issued_asset_requires_same_issuer():
    req = AnalysisRequest(network=Network.TESTNET, target=T, period=REQ.period, asset=Asset.issued("USDC", ISS))
    fetch, _ = pager([[rec(2, "2026-12-03T00:00:00Z", asset=("credit_alphanum4", "USDC", ISS)),
                       rec(1, "2026-12-03T00:00:00Z", asset=("credit_alphanum4", "USDC", P1))]])
    res = collect_payments(req, "u0", fetch)
    assert [p.operation_id for p in res.payments] == ["2"] and res.excluded["other_asset"] == 1


def test_deduplicates_operation_ids_across_pages():
    fetch, _ = pager([[rec(2, "2026-12-03T00:00:00Z")], [rec(2, "2026-12-03T00:00:00Z"), rec(1, "2026-12-02T12:00:00Z")]])
    res = collect_payments(REQ, "u0", fetch)
    assert [p.operation_id for p in res.payments] == ["1", "2"] and res.duplicates_dropped == 1


def test_history_ending_inside_period_is_complete():
    fetch, _ = pager([[rec(1, "2026-12-03T00:00:00Z")]])
    res = collect_payments(REQ, "u0", fetch)
    assert res.quality.coverage is Coverage.COMPLETE and len(res.payments) == 1


def test_page_cap_is_disclosed_as_partial():
    fetch, calls = pager([[rec(3, "2026-12-03T00:00:00Z")], [rec(2, "2026-12-03T00:00:00Z")], [rec(1, "2026-12-03T00:00:00Z")]])
    res = collect_payments(REQ, "u0", fetch, max_pages=2)
    assert res.quality.coverage is Coverage.PARTIAL and len(calls) == 2
    assert "page cap" in res.quality.partial_reasons[0] and len(res.payments) == 2


def test_source_error_midway_is_partial_and_first_page_error_is_failed():
    pages = {"u0": {"_embedded": {"records": [rec(2, "2026-12-03T00:00:00Z")]}, "_links": {"next": {"href": "u1"}}}}

    def flaky(u):
        if u in pages:
            return pages[u]
        raise HorizonError("timeout")
    res = collect_payments(REQ, "u0", flaky)
    assert res.quality.coverage is Coverage.PARTIAL and len(res.payments) == 1

    def down(u):
        raise HorizonError("HTTP 503")
    res = collect_payments(REQ, "u0", down)
    assert res.quality.coverage is Coverage.FAILED and res.payments == []


def test_invalid_record_is_excluded_and_disclosed():
    fetch, _ = pager([[rec(2, "2026-12-03T00:00:00Z", amount="1.00000001"), rec(1, "2026-12-03T00:00:00Z")]])
    res = collect_payments(REQ, "u0", fetch)
    assert [p.operation_id for p in res.payments] == ["1"] and res.excluded["invalid_record"] == 1
    assert res.quality.coverage is Coverage.PARTIAL


def test_empty_result_is_complete_not_error():
    fetch, _ = pager([[]])
    res = collect_payments(REQ, "u0", fetch)
    assert res.quality.coverage is Coverage.COMPLETE and res.payments == []


def test_outgoing_payments_are_kept_with_their_own_exclusions():
    Q = "GCGSAFWZ5N62GIIHIHICZQO663LPRSXDPMXAMN2KS4ONMXUYPIBWUTZY"
    fetch, calls = pager([[
        rec(9, "2026-12-03T09:00:00Z", to=P1, frm=T, amount="0.4000000"),
        rec(8, "2026-12-03T08:00:00Z", to=Q, frm=T),
        rec(7, "2026-12-03T07:00:00Z", to=P1, frm=T, ok=False),
        rec(6, "2026-12-03T06:00:00Z", to=P1, frm=T, asset=("credit_alphanum4", "USDC", ISS)),
        rec(5, "2026-12-03T05:00:00Z", to=T, frm=T),           # self-payment: stays an incoming record, never outgoing
        rec(4, "2026-12-01T05:00:00Z", to=P1, frm=T),          # before the period
        rec(3, "2026-12-01T04:00:00Z")]])
    res = collect_payments(REQ, "u0", fetch)
    assert [o.operation_id for o in res.outgoing] == ["8", "9"]
    assert res.outgoing_excluded == {"failed_transaction": 1, "other_asset": 1}
    assert [p.operation_id for p in res.payments] == ["5"] and len(calls) == 1      # same walk, no extra request
