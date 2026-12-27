from datetime import datetime, timezone

from app.core.relationships import Status, build_relationships
from app.schemas.analysis import Asset, PaymentOperation
from app.stellar.horizon_client import HorizonError

T = "GAIPQXYCAOKKK6LADPYJ34SIIZX3B35IJUFBZJZ2QUWVM6JQOTFC6MLE"
A = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
B = "GAYTWNZ5NKCNDCCAWU3US4JLIMRDHHEBPZEVRCHCA6HAV7BSL2MFNHQR"
C = "GCGSAFWZ5N62GIIHIHICZQO663LPRSXDPMXAMN2KS4ONMXUYPIBWUTZY"
F = "GAIH3ULLFQ4DGSECF2AR555KZ4KNDGEKN4AFI4SU2M7B43MGK3QJZNSR"
BASE = "https://h"
UTC = timezone.utc


def pay(i, payer, stroops, tx):
    return PaymentOperation(operation_id=str(i), transaction_hash=tx, transaction_successful=True,
                            created_at=datetime(2026, 12, 1, 0, 0, i, tzinfo=UTC), payer=payer, recipient=T,
                            asset=Asset.native(), amount_stroops=stroops, source_url=f"{BASE}/operations/{i}")


def first_op(account, kind, funder=None):
    rec = {"type": kind, "_links": {"self": {"href": f"{BASE}/operations/first-{account[:4]}"}}}
    if kind == "create_account":
        rec.update(account=account, funder=funder)
    return {"_embedded": {"records": [rec]}}


def tx(fee_account, fee, bump=False):
    d = {"fee_account": fee_account, "fee_charged": str(fee)}
    if bump:
        d["fee_bump_transaction"] = {"hash": "x"}
    return d


def make_fetch(table):
    def fetch(url):
        v = table[url]
        if isinstance(v, Exception):
            raise v
        return v
    return fetch


PAYMENTS = [pay(1, A, 50, "t1"), pay(2, A, 30, "t1"), pay(3, B, 100, "t2"), pay(4, C, 5, "t3")]  # A has 2 ops in one tx


def table():
    return {
        f"{BASE}/accounts/{A}/operations?order=asc&limit=1": first_op(A, "create_account", F),
        f"{BASE}/accounts/{B}/operations?order=asc&limit=1": first_op(B, "begin_sponsoring_future_reserves"),
        f"{BASE}/accounts/{C}/operations?order=asc&limit=1": HorizonError("timeout"),
        f"{BASE}/transactions/t1": tx(A, 100),
        f"{BASE}/transactions/t2": tx(F, 200, bump=True),
        f"{BASE}/transactions/t3": HorizonError("HTTP 500"),
    }


def test_edges_are_observed_payer_to_target_only_with_sources():
    r = build_relationships(PAYMENTS, T, make_fetch(table()), BASE)
    assert [(e.source, e.target, e.payment_count, e.volume_stroops) for e in r.edges] == [(B, T, 1, 100), (A, T, 2, 80), (C, T, 1, 5)]
    assert all(e.kind == "observed" and e.target == T for e in r.edges)
    assert not any(e.source == T for e in r.edges)                     # no invented return edge
    assert r.edges[1].source_urls == (f"{BASE}/operations/1", f"{BASE}/operations/2")


def test_known_and_unknown_funders_are_separate():
    r = build_relationships(PAYMENTS, T, make_fetch(table()), BASE)
    by = {f.account: f for f in r.funders}
    assert by[A].status is Status.OBSERVED and by[A].funder == F and by[A].source_url
    assert by[B].status is Status.UNKNOWN and by[B].funder is None and "begin_sponsoring" in by[B].reason
    assert by[C].status is Status.UNKNOWN and "lookup failed" in by[C].reason
    assert r.funder_groups == {F: 1}                                  # only observed funders grouped


def test_fee_counted_once_per_transaction_and_unknown_reported():
    r = build_relationships(PAYMENTS, T, make_fetch(table()), BASE)
    fp = {f.fee_account: f for f in r.fee_payers}
    assert fp[A].transaction_count == 1 and fp[A].fee_charged_stroops == 100   # t1 holds two payment ops, fee once
    assert fp[F].fee_bump_transactions == 1 and fp[F].fee_charged_stroops == 200
    assert r.transactions_total == 3 and r.transactions_fee_unknown == ("t3",)
    assert sum(f.fee_charged_stroops for f in r.fee_payers) == 300     # unknown tx fee is not guessed


def test_truncation_and_lookup_limits_are_disclosed():
    r = build_relationships(PAYMENTS, T, make_fetch(table()), BASE, max_edges=2, max_refs=1, max_lookups=1)
    assert r.edges_truncated and r.edges_total == 3 and len(r.edges) == 2
    assert r.edges[1].refs_truncated and len(r.edges[1].operation_ids) == 1
    assert r.funder_lookups_skipped == 2 and len(r.funders) == 1 and r.funders[0].account == B
    assert any("truncated" in n for n in r.notes) and any("skipped" in n for n in r.notes)


def test_empty_payments_yield_empty_report():
    r = build_relationships([], T, make_fetch({}), BASE)
    assert r.edges == () and r.funders == () and r.fee_payers == () and not r.edges_truncated


def test_transaction_fee_lookup_limit_is_disclosed():
    r = build_relationships(PAYMENTS, T, make_fetch(table()), BASE, max_tx_lookups=1)
    assert r.transactions_total == 3 and r.transactions_not_looked_up == 2 and len(r.fee_payers) == 1
    assert any("Fee lookup skipped" in n for n in r.notes)
