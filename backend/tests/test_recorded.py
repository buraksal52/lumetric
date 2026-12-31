"""HACK-07: recorded demo data loads without network access; the original evidence stays as recorded; the derived evidence is separate."""
import copy
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.evidence import verify_evidence
from app.main import create_app
from app.storage.repository import InMemoryRepository

REC = Path(__file__).resolve().parents[2] / "demo" / "records" / "demo02"


def load(name):
    return json.loads((REC / name).read_text())


def offline_client():
    def no_network(network):
        def fetch(url):
            raise AssertionError(f"network access attempted: {url}")
        return fetch, "https://offline.invalid"
    return TestClient(create_app(repo=InMemoryRepository(), fetch_factory=no_network))


def post(c, analysis, evidence):
    return c.post("/analyses/import-recorded", json={"analysis": analysis, "evidence": evidence, "source_file": "demo02/target_a"})


def test_a_recording_loads_offline_and_keeps_the_original_evidence_untouched():
    c = offline_client()
    a, e = load("target_a_analysis.json"), load("target_a_evidence.json")
    r = post(c, a, e)
    assert r.status_code == 201, r.text
    body = r.json()
    new_id = body["id"]
    assert new_id != a["id"] and body["is_recorded"] and body["original"]["analysis_id"] == a["id"]
    orig = c.get(f"/analyses/{new_id}/recorded/original-evidence").json()
    assert orig == e and verify_evidence(orig) and orig["integrity"]["hash"] == body["original"]["hash"] == e["integrity"]["hash"]
    assert body["original"]["verified_now"] is True


def test_the_derived_evidence_is_a_different_document_with_its_own_hash_and_the_difference_is_explained():
    c = offline_client()
    a, e = load("target_a_analysis.json"), load("target_a_evidence.json")
    new_id = post(c, a, e).json()["id"]
    derived = c.get(f"/analyses/{new_id}/evidence").json()
    info = c.get(f"/analyses/{new_id}/recorded").json()
    assert verify_evidence(derived) and derived["integrity"]["hash"] == info["derived"]["hash"]
    assert info["derived"]["hash"] != info["original"]["hash"] and info["hashes_equal"] is False
    assert any("new analysis id" in x for x in info["why_different"])
    assert "not valid for the derived content" in info["statement"]
    label = derived["input"]["label"]
    assert label.startswith("RECORDED DEMO DATA") and "SYNTHETIC DEMO DATA" in label       # both labels survive


def test_everything_the_dashboard_needs_is_served_for_a_recording_without_network():
    c = offline_client()
    new_id = post(c, load("target_b_analysis.json"), load("target_b_evidence.json")).json()["id"]
    for path in ("findings", "signals", "confidence", "questions", "flow", "plan"):
        assert c.get(f"/analyses/{new_id}/{path}").status_code == 200, path
    rec = c.get(f"/analyses/{new_id}").json()
    assert rec["status"] == "complete" and rec["request"]["label"].startswith("RECORDED DEMO DATA")
    assert c.get(f"/analyses/{new_id}/findings").json()["findings"]          # computed from the stored result


def test_a_tampered_or_mismatched_evidence_file_is_refused_not_loaded():
    c = offline_client()
    a, e = load("target_a_analysis.json"), load("target_a_evidence.json")
    bad = copy.deepcopy(e)
    bad["input"]["label"] = "changed after recording"
    r = post(c, a, bad)
    assert r.status_code == 422 and "own hash" in r.json()["detail"]
    r = post(c, a, load("target_b_evidence.json"))
    assert r.status_code == 422 and "different analysis" in r.json()["detail"]
    assert c.get("/analyses").json() == []                                   # nothing was stored by a refused load


def test_an_unfinished_or_empty_analysis_is_refused_and_unknown_ids_are_404():
    c = offline_client()
    a, e = load("target_a_analysis.json"), load("target_a_evidence.json")
    assert post(c, {**a, "status": "queued"}, e).status_code == 422
    assert post(c, {k: v for k, v in a.items() if k != "result"}, e).status_code == 422
    assert c.get("/analyses/nope/recorded").status_code == 404
