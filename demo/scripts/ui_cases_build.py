"""Build the six result cases that ui_cdp_check.mjs needs, from LIVE read-only Horizon data, and write how each was made.
Usage (backend venv, backend running; needs stellar_sdk for the failed case): python demo/scripts/ui_cases_build.py BASE_URL IDS_FILE [PROVENANCE_JSON]
Nothing is edited or faked: every case is a normal analysis request. Partial and no-estimate come from real request choices
(a period that has not ended; no cost inputs), not from changed records. Testnet cases need the accounts below to still exist.
The 'many' case reads a busy PUBLIC-network address (Mainnet, GET requests only, no transaction is sent).
"""
import json, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

base, ids_file = sys.argv[1].rstrip("/"), sys.argv[2]
prov_file = sys.argv[3] if len(sys.argv) > 3 else None
EX = "GAALBOTQMOI5ITN2TOKDYXFSG2V74LJUNH622FMUQAGP7CCRZZF54O5A"        # the example target: create 2026-12-27T21:49:20Z, 5 payments 21:49:40-21:50:00
BUSY = "GAQZU7Y7GB3E4XOA3ZXEZDOTIEIWQRYOAIVJ6STY2YTUQAGZL3GYJCXG"      # busy public address (HARD-04 / DATA-06 record)
COSTS = {"base_fee_stroops_per_operation": 100, "annual_opportunity_rate": "0.05"}
now = datetime.now(timezone.utc).replace(microsecond=0)
iso = lambda d: d.isoformat().replace("+00:00", "Z")
body = lambda net, t, s, e, costs=COSTS, lock="7": {"network": net, "target": t, "start": s, "end": e, "asset": {"type": "native"}, "scenario": {"lock_days": lock}, "costs": costs}
CASES = {
    "complete":   ("live Testnet read", "the example target, the day of its payments (5 payments); same request as the in-app example", body("testnet", EX, "2026-12-27T00:00:00Z", "2026-12-28T00:00:00Z")),
    "partial":    ("live Testnet read", "same target; the period ends in the future, so the collector reports partial by design (period not ended)", body("testnet", EX, "2026-12-27T00:00:00Z", iso(now + timedelta(days=2)))),
    "noestimate": ("live Testnet read", "same target and period as complete, but no cost inputs, so the plan cannot be priced", body("testnet", EX, "2026-12-27T00:00:00Z", "2026-12-28T00:00:00Z", costs={}, lock=None)),
    "zero":       ("live Testnet read", "same target, a period before the account existed: no payments", body("testnet", EX, "2026-12-26T00:00:00Z", "2026-12-26T12:00:00Z")),
    "one":        ("live Testnet read", "same target, a 12-second window that holds only the first payment", body("testnet", EX, "2026-12-27T21:49:38Z", "2026-12-27T21:49:42Z")),
    "many":       ("live Mainnet read-only", "busy public address, the last 3 hours; more than 60 payments expected", body("public", BUSY, iso(now - timedelta(hours=3, minutes=2)), iso(now - timedelta(minutes=2)))),
}
# Extra cases for the state checks (written to IDS_FILE + ".extra", not read by ui_cdp_check.mjs).
from stellar_sdk import Keypair
NOACC = Keypair.random().public_key   # a valid address that holds no Testnet account (never funded; the secret is discarded; used only to read a 404)
EXTRA = {
    "partial24":  ("live Testnet read", "24-hour period ending in the future (partial by design), the same length as complete: for the side-by-side partial pair", body("testnet", EX, iso(now - timedelta(hours=12)), iso(now + timedelta(hours=12)))),
    "lock30":     ("live Testnet read", "same request as complete with 30 lock days instead of 7: for the side-by-side different-parameters pair", body("testnet", EX, "2026-12-27T00:00:00Z", "2026-12-28T00:00:00Z", lock="30")),
    "failed":     ("live Testnet read", "an address with no Testnet account: Horizon answers 404 and the analysis is expected to fail", body("testnet", NOACC, "2026-12-27T00:00:00Z", "2026-12-28T00:00:00Z")),
}
post = lambda path, b: json.load(urllib.request.urlopen(urllib.request.Request(base + path, data=json.dumps(b).encode(), headers={"content-type": "application/json"}), timeout=90))
get = lambda path: json.load(urllib.request.urlopen(base + path, timeout=90))
ids, prov = {}, {"built_at": iso(now), "note": "Every case is an ordinary analysis of live public data read at built_at. None is a recorded, synthetic or edited record.", "cases": {}}
extra_ids = {}
for name, (kind, why, b) in {**CASES, **EXTRA}.items():
    if b["scenario"]["lock_days"] is None:
        b["scenario"] = {}
    rec = post("/analyses", b)
    for _ in range(180):
        rec = get(f"/analyses/{rec['id']}")
        if rec["status"] in ("complete", "partial", "failed"): break
        time.sleep(1)
    res = rec.get("result") or {}
    act = (res.get("observations") or {}).get("activity") or {}
    sc = res.get("scenario") or {}
    (extra_ids if name in EXTRA else ids)[name] = rec["id"]
    prov["cases"][name] = {"id": rec["id"], "data": kind, "why": why, "request": b, "status": rec["status"], "coverage": (res.get("data_quality") or {}).get("coverage"),
                           "payments": act.get("payment_count"), "payers": act.get("distinct_payers"), "estimate_stroops": sc.get("estimated_total_stroops"), "scenario_status": sc.get("status")}
    print(f"{name:10} {rec['status']:9} payments={act.get('payment_count')} estimate={sc.get('estimated_total_stroops')} ({kind})")
open(ids_file, "w").write("\n".join(f"{k} {v}" for k, v in ids.items()) + "\n")
open(ids_file + ".extra", "w").write("\n".join(f"{k} {v}" for k, v in extra_ids.items()) + "\n")
if prov_file: json.dump(prov, open(prov_file, "w"), indent=1)
