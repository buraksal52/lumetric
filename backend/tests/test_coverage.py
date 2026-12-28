from tests.test_api import BASE, BODY, RECORDS, T, client, make_fetch


def run(fetch, body=BODY):
    c, _ = client(fetch)
    aid = c.post("/analyses", json=body).json()["id"]
    return c, aid, c.get(f"/analyses/{aid}").json()


def tx_fetch(base):
    """make_fetch variant whose transaction lookups report a ledger."""
    def fetch(url):
        if "/transactions/" in url:
            n = int(url.rsplit("tx", 1)[1])
            return {"fee_account": "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5", "fee_charged": "100", "ledger": 1000 + n}
        return base(url)
    return fetch


def test_complete_report_has_all_sections():
    _, _, rec = run(make_fetch())
    r = rec["result"]["coverage_report"]
    assert r["status"] == "complete" and r["reasons"] == [] and "Complete =" in r["complete_means"]
    assert r["requested_period"] == {"start": "2026-12-02T00:00:00+00:00", "end_exclusive": "2026-12-04T00:00:00+00:00"}
    w = r["examined_window"]
    assert w["newest_record_at"].startswith("2026-12-03T12:00:00") and w["oldest_record_at"].startswith("2026-12-02T01:00:00")
    assert w["stop_reason"] == "feed_exhausted"
    assert r["pagination"]["records_seen"] == 3 and r["pagination"]["page_limit"] == 200 and r["pagination"]["max_pages"] == 50
    assert r["limits"]["relationships"]["max_transaction_lookups"] == 200
    assert r["errors"] == [] and r["source"]["base_url"] == BASE
    assert r["fee_payers"]["fee_known"] == 3 and r["fee_payers"]["fee_unknown"] == 0
    assert r["funders"]["observed"] == 2 and r["funders"]["unknown"] == 0


def test_ledger_range_unavailable_when_lookups_report_none():
    _, _, rec = run(make_fetch())
    assert rec["result"]["coverage_report"]["ledger_range"]["status"] == "unavailable"


def test_ledger_range_from_transaction_lookups():
    _, aid, rec = run(tx_fetch(make_fetch()))
    lr = rec["result"]["coverage_report"]["ledger_range"]
    assert lr["status"] == "from_looked_up_transactions" and (lr["min"], lr["max"]) == (1001, 1003)


def test_source_error_is_partial_with_structured_error():
    _, _, rec = run(make_fetch(fail_after_first=True))
    r = rec["result"]["coverage_report"]
    assert r["status"] == "partial" and r["examined_window"]["stop_reason"] == "source_error"
    assert any("timeout" in e for e in r["errors"]) and r["reasons"]


def test_failed_collection_still_has_a_report():
    _, _, rec = run(make_fetch(fail_payments="Horizon 404"))
    r = rec["result"]["coverage_report"]
    assert rec["status"] == "failed" and r["status"] == "failed" and r["pagination"]["pages_fetched"] == 0
    assert r["ledger_range"]["status"] == "unavailable" and r["funders"] is None


def test_empty_period_complete_with_no_window_claims():
    body = dict(BODY, start="2026-11-01T00:00:00Z", end="2026-11-02T00:00:00Z")
    _, _, rec = run(make_fetch(), body)
    r = rec["result"]["coverage_report"]
    assert r["status"] == "complete" and r["examined_window"]["oldest_record_at"] is not None


def test_evidence_carries_report_and_ledger_unknown_only_when_unavailable():
    c, aid, _ = run(make_fetch())
    ev = c.get(f"/analyses/{aid}/evidence").json()
    assert ev["coverage_report"]["status"] == "complete"
    assert any(u.startswith("ledger_range") for u in ev["unknown_fields"])
    c2, aid2, _ = run(tx_fetch(make_fetch()))
    ev2 = c2.get(f"/analyses/{aid2}/evidence").json()
    assert not any(u.startswith("ledger_range") for u in ev2["unknown_fields"])


def test_period_ending_in_the_future_is_partial_not_complete():
    body = dict(BODY, start="2026-12-02T00:00:00Z", end="2999-01-01T00:00:00Z")
    _, _, rec = run(make_fetch(), body)
    r = rec["result"]["coverage_report"]
    assert rec["status"] == "partial" and r["status"] == "partial" and r["period_ended_at_collection"] is False
    assert any("ends in the future" in x for x in r["reasons"])
    assert rec["result"]["scenario"]["status"] == "partial_data"


def test_finished_period_reports_period_ended():
    _, _, rec = run(make_fetch())
    assert rec["result"]["coverage_report"]["period_ended_at_collection"] is True
