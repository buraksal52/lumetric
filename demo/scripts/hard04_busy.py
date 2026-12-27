"""HARD-04 (c, d): read-only analysis of a busy PUBLIC-network address over a multi-day period; records pages, timing and coverage.
Usage (from backend/, backend venv): PYTHONPATH=. python ../demo/scripts/hard04_busy.py ADDRESS DAYS [OUT_JSON]
Nothing is sent to the network except Horizon GET requests. Public-network data, not Testnet.
"""
import json, sys, time
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app.main import create_app
from app.storage.repository import InMemoryRepository

addr, days = sys.argv[1], int(sys.argv[2])
out = sys.argv[3] if len(sys.argv) > 3 else "../demo/records/hard04_busy_public.json"
end = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=2)
start = end - timedelta(days=days)
c = TestClient(create_app(repo=InMemoryRepository()))
body = {"network": "public", "target": addr, "start": start.isoformat().replace("+00:00", "Z"), "end": end.isoformat().replace("+00:00", "Z"), "asset": {"type": "native"}}
t = time.time()
r = c.post("/analyses", json=body); assert r.status_code == 202, r.text
a = c.get(f"/analyses/{r.json()['id']}").json()
secs = round(time.time() - t, 1)
res = a["result"] or {}
q = res.get("data_quality", {}); cov = res.get("coverage_report", {})
rec = {"network": "public", "read_only": True, "target": addr, "period": [body["start"], body["end"]], "seconds": secs, "status": a["status"], "error": a.get("error"),
       "coverage": q.get("coverage"), "pages_fetched": q.get("pages_fetched"), "records_seen": q.get("records_seen"), "stop_reason": (q.get("detail") or {}).get("stop_reason"),
       "partial_reasons": q.get("partial_reasons"), "payments_counted": (res.get("observations") or {}).get("activity", {}).get("payment_count"),
       "oldest_record_at": (q.get("detail") or {}).get("oldest_record_at"), "newest_record_at": (q.get("detail") or {}).get("newest_record_at"),
       "relationship_note": res.get("incomplete_reasons")}
json.dump(rec, open(out, "w"), indent=1, sort_keys=True); print(json.dumps(rec, indent=1))
