"""DEMO-BE: run one real Testnet analysis through a running backend and save the outputs.
Usage: python demo/scripts/demo_backend.py BASE_URL TARGET START END [OUT_DIR]
Example: python demo/scripts/demo_backend.py http://127.0.0.1:8077 G... 2026-12-27T00:00:00Z 2026-12-28T00:00:00Z
Saves analysis.json, evidence.json, plan.json, questions.json and verifies the evidence hash independently.
"""
import hashlib, json, os, sys, time
import httpx

base, target, start, end = sys.argv[1:5]
out = sys.argv[5] if len(sys.argv) > 5 else os.path.join(os.path.dirname(__file__), "..", "records")
os.makedirs(out, exist_ok=True)
body = {"network": "testnet", "target": target, "start": start, "end": end, "asset": {"type": "native"},
        "scenario": {"lock_days": "1"},
        "costs": {"base_fee_stroops_per_operation": 100, "annual_opportunity_rate": "0.05"}}
c = httpx.Client(base_url=base, timeout=60)
aid = c.post("/analyses", json=body, headers={"Idempotency-Key": f"demo-be-{target[:8]}-{start}"}).json()["id"]
for _ in range(120):
    rec = c.get(f"/analyses/{aid}").json()
    if rec["status"] in ("complete", "partial", "failed"):
        break
    time.sleep(1)
save = lambda name, obj: json.dump(obj, open(os.path.join(out, name), "w"), indent=1, sort_keys=True)
save("analysis.json", rec)
r = rec["result"] or {}
act = (r.get("observations") or {}).get("activity") or {}
print("status:", rec["status"], "| payments:", act.get("payment_count"), "payers:", act.get("distinct_payers"), "volume_stroops:", act.get("volume_stroops"))
print("estimate_stroops:", (r.get("scenario") or {}).get("estimated_total_stroops"), "| coverage:", (r.get("coverage_report") or {}).get("status"))
if rec["status"] == "failed":
    sys.exit(1)
ev = c.get(f"/analyses/{aid}/evidence").json()
save("evidence.json", ev)
body_ = {k: v for k, v in ev.items() if k != "integrity"}
canon = json.dumps(body_, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
ok = hashlib.sha256(canon).hexdigest() == ev["integrity"]["hash"]
print("evidence hash independently recomputed:", "MATCH" if ok else "MISMATCH", ev["integrity"]["hash"][:16] + "…")
save("plan.json", c.get(f"/analyses/{aid}/plan").json())
save("questions.json", c.get(f"/analyses/{aid}/questions").json())
ops = ev["observed"]["operations"] if ev.get("observed") else []
print("operation links:", [o["source_url"] for o in ops][:3])
sys.exit(0 if ok else 2)
