"""Load the recorded demo analyses into a running backend WITHOUT any network access to Stellar (HACK-07).

Usage: python demo/scripts/load_recorded.py [BASE_URL]      (default http://localhost:8000; standard library only)

Each recording is an analysis file plus its original evidence file. The backend checks that the evidence matches its own hash and
belongs to the analysis, stores the original evidence untouched and creates a NEW analysis labelled "RECORDED DEMO DATA". The
dashboard recomputes its figures from the stored result, so the evidence it serves for the loaded record is a separate, derived
document with a different hash; the original hash stays with the original file. Both hashes are printed.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

base = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
rec = Path(__file__).resolve().parents[1] / "records"
SETS = [
    ("DEMO-02 target A (regenerated 2026-12-31)", rec / "demo02" / "target_a_analysis.json", rec / "demo02" / "target_a_evidence.json"),
    ("DEMO-02 target B (regenerated 2026-12-31)", rec / "demo02" / "target_b_analysis.json", rec / "demo02" / "target_b_evidence.json"),
    ("DEMO-02 target A (archive 2026-12-28)", rec / "demo02_archive_2026-12-28" / "target_a_analysis.json", rec / "demo02_archive_2026-12-28" / "target_a_evidence.json"),
    ("DEMO-02 target B (archive 2026-12-28)", rec / "demo02_archive_2026-12-28" / "target_b_analysis.json", rec / "demo02_archive_2026-12-28" / "target_b_evidence.json"),
    ("EXP-02 target (2026-12-27)", rec / "analysis.json", rec / "evidence.json"),
]
failed = 0
for name, a, e in SETS:
    if not (a.exists() and e.exists()):
        print(f"SKIP {name}: file missing")
        continue
    body = json.dumps({"analysis": json.loads(a.read_text()), "evidence": json.loads(e.read_text()), "source_file": str(a.relative_to(rec.parent.parent))}).encode()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(base + "/analyses/import-recorded", data=body, headers={"content-type": "application/json"}), timeout=60))
    except urllib.error.HTTPError as err:
        failed += 1
        print(f"FAIL {name}: {err.code} {err.read().decode()[:200]}")
        continue
    print(f"ok   {name}\n     new id {r['id']}\n     original evidence hash {r['original']['hash']} (version {r['original']['evidence_version']}, matches its own content: {r['original']['verified_now']})"
          f"\n     derived evidence hash  {r['derived']['hash']} (version {r['derived']['evidence_version']})   hashes equal: {r['hashes_equal']}")
    print(f"     open: #/analysis/{r['id']}")
sys.exit(1 if failed else 0)
