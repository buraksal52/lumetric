import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.core import glossary
from app.core.evidence import compute_hash, verify_evidence
from app.core.glossary import ENTRIES, FIELDS, GLOSSARY_VERSION, build_glossary
from app.main import create_app
from app.storage.repository import InMemoryRepository
from tests.test_evidence import run

FRONTEND_SRC = Path(__file__).resolve().parents[2] / "frontend" / "src"
EXPECTED = {"volume", "payment_count", "unique_payers", "self_payments", "daily_series", "top_payer_share", "funder", "fee_payer",
            "transaction_fees", "capital_opportunity_cost", "other_nonrecoverable", "external_service", "estimated_total",
            "grant_ratio", "decision_band", "net_margin", "reward_ceiling", "confidence_level", "network_parameters", "testnet_validation", "result_status", "sensitivity_delta", "data_quality", "evidence_hash"}
# Claims that must never appear in the descriptive fields; limits and disclaimers belong in "not_mean".
BANNED = ("fraud", "safe", "minimum", "real user", "customer", "guarantee", "proves", "proven")


def test_every_expected_metric_has_a_complete_entry():
    assert set(ENTRIES) == EXPECTED
    for key, e in ENTRIES.items():
        assert tuple(e) == FIELDS, key
        assert all(e[f].strip() for f in FIELDS), key
        assert len(e["not_mean"]) > 30, key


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
    assert g == build_glossary() and g["version"] == GLOSSARY_VERSION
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
