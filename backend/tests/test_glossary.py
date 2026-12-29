import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.core import glossary
from app.core.evidence import compute_hash, verify_evidence
from app.core.glossary import ENTRIES, FIELDS, GLOSSARY_VERSION, GROUPS, build_glossary
from app.core.findings import generate_findings
from app.core.signals import build_signals
from app.main import create_app
from app.storage.repository import InMemoryRepository
from tests.test_evidence import run

FRONTEND_SRC = Path(__file__).resolve().parents[2] / "frontend" / "src"
EXPECTED = {"volume", "payment_count", "unique_payers", "self_payments", "daily_series", "top_payer_share", "funder", "fee_payer",
            "transaction_fees", "capital_opportunity_cost", "other_nonrecoverable", "external_service", "estimated_total",
            "grant_ratio", "decision_band", "net_margin", "reward_ceiling", "confidence_level", "network_parameters", "testnet_validation", "result_status", "sensitivity_delta", "data_quality", "evidence_hash"}
NEW_IN_2_0 = {"stroop", "amount_roundness", "horizon", "base_reserve", "lock_days", "annual_rate", "scenario_controlled_target",
              "scenario_sponsored_fee", "scenario_new_account", "scenario_third_party_target", "coverage", "fee_bump_sponsorship",
              "profiles", "example_policy", "data_kinds"}
NEW_IN_2_1 = {"amount_repeat", "payments_per_transaction", "same_ledger", "payment_regularity", "payer_turnover", "payer_concentration",
              "fee_paid_by_target", "cost_normalization"}
NEW_IN_2_2 = {"account_age", "opening_balance", "memo_use", "outgoing_payments", "returned_share", "net_remaining_volume"}
# Claims that must never appear in the descriptive fields; limits and disclaimers belong in "not_mean".
BANNED = ("fraud", "safe", "minimum", "real user", "customer", "guarantee", "proves", "proven")


def test_every_expected_metric_has_a_complete_entry():
    assert set(ENTRIES) == EXPECTED | NEW_IN_2_0 | NEW_IN_2_1 | NEW_IN_2_2
    for key, e in ENTRIES.items():
        assert tuple(e) == FIELDS, key
        assert all(e[f].strip() for f in FIELDS), key
        assert len(e["not_mean"]) > 30, key


def test_every_entry_has_a_group_a_plain_sentence_and_a_reason():
    for key, e in ENTRIES.items():
        assert e["group"] in GROUPS, key
        assert e["short"].strip().endswith("."), key
        assert len(e["short"]) <= 200 and e["short"].count(". ") == 0, (key, "short must be a single sentence")
        assert len(e["why"]) > 30 and e["why"].strip().endswith("."), key
    assert {e["group"] for e in ENTRIES.values()} == set(GROUPS)
    kinds = ENTRIES["data_kinds"]
    assert "observed" in kinds["short"].lower() and "assumed" in kinds["short"].lower() and "unknown" in kinds["short"].lower()
    assert "never filled in" in kinds["not_mean"]


def test_every_glossary_key_used_by_findings_and_signals_resolves():
    from tests.test_signals import res, funder
    from tests.test_api import A, B, F
    r = res([10_000_000] * 6, [3] * 6, [funder(A, F), funder(B, F)])
    keys = {s["glossary"] for s in build_signals(r)["signals"]}
    assert None not in keys and keys <= set(ENTRIES), keys
    r["observations"]["activity"].update({"distinct_payers": 2, "volume_stroops": 60_000_000, "daily": []})
    f = generate_findings(r)
    assert {x["glossary"] for x in f["findings"]} <= set(ENTRIES)


def test_new_wording_makes_no_forbidden_claims_and_names_no_intent():
    for key, e in ENTRIES.items():
        for f in ("short", "why", "measures", "calculated", "read"):
            low = e[f].lower()
            assert not any(w in low for w in BANNED + ("fake", "attacker", "guilty", "suspicious", "scam")), (key, f)


def test_descriptive_fields_make_no_forbidden_claims():
    for key, e in ENTRIES.items():
        for f in ("measures", "calculated", "read"):
            low = e[f].lower()
            assert not any(w in low for w in BANNED), (key, f)


def test_dashboard_metric_keys_all_have_entries():
    """Every <Help k="..."> or k="..." key used by the dashboard components must exist in the glossary."""
    used: set[str] = set()
    for f in (FRONTEND_SRC / "components").glob("*.tsx"):
        if f.name == "Help.tsx":
            continue
        used |= set(re.findall(r'\bk="([a-z_]+)"', f.read_text()))
    assert used, "no glossary keys found in the dashboard components"
    assert used <= set(ENTRIES), sorted(used - set(ENTRIES))


def test_glossary_endpoint_and_evidence_embedding():
    c, aid = run()
    g = c.get("/glossary").json()
    assert g == build_glossary() and g["version"] == GLOSSARY_VERSION == "2.3" and set(g["groups"]) == set(GROUPS)
    ev = c.get(f"/analyses/{aid}/evidence").json()
    assert ev["glossary"] == g and ev["versions"]["glossary"] == GLOSSARY_VERSION and verify_evidence(ev)


def test_evidence_hash_changes_with_glossary_version_and_wording(monkeypatch):
    c, aid = run()
    base = c.get(f"/analyses/{aid}/evidence").json()
    doc = {k: v for k, v in base.items()}
    altered = {**doc, "glossary": {**doc["glossary"], "version": "9.9"}}
    assert compute_hash(altered) != base["integrity"]["hash"]
    monkeypatch.setitem(glossary.ENTRIES, "volume", {**ENTRIES["volume"], "read": "changed wording"})
    again = c.get(f"/analyses/{aid}/evidence").json()
    assert again["integrity"]["hash"] != base["integrity"]["hash"]


def test_glossary_endpoint_respects_the_optional_token(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "t0k")
    c = TestClient(create_app(repo=InMemoryRepository()))
    assert c.get("/glossary").status_code == 401
    assert c.get("/glossary", headers={"Authorization": "Bearer t0k"}).status_code == 200
