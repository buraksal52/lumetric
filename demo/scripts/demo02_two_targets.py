"""DEMO-02: two SYNTHETIC Testnet targets with the same payment count and volume but different structure, analysed by a running backend.
Usage (backend venv): python demo/scripts/demo02_two_targets.py BASE_URL [OUT_DIR]
  A "independent": 4 payers, each created by its own separately friendbot-funded funder, each pays the target 25 XLM and pays its own fee.
  B "self-generated, sponsored": 1 payer, funded by the same funder that created the target, makes 4 payments of 25 XLM;
    every transaction is a fee-bump paid by a separate sponsor account.
All accounts are throwaway Testnet keys held in memory only. The data is synthetic and says nothing about any real project.
Writes target_a/target_b analysis + evidence JSON, the transaction references, and a summary with both evidence hashes.
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

base = sys.argv[1].rstrip("/")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "..", "records", "demo02")
os.makedirs(out, exist_ok=True)
H, UA, PASS = "https://horizon-testnet.stellar.org", {"User-Agent": "curl/8"}, Network.TESTNET_NETWORK_PASSPHRASE
server = Server(H)
AMOUNT, P = "25.0000000", 4           # 4 payments x 25 XLM = 100 XLM for both targets
fund = lambda k: urllib.request.urlopen(urllib.request.Request(f"https://friendbot.stellar.org/?addr={k.public_key}", headers=UA), timeout=60).read()
now = lambda: datetime.now(timezone.utc)
iso = lambda d: d.replace(microsecond=0).isoformat().replace("+00:00", "Z")

def send(src, dest, sponsor=None):
    b = TransactionBuilder(server.load_account(src.public_key), PASS, base_fee=100).append_payment_op(dest.public_key, Asset.native(), AMOUNT).set_timeout(60)
    tx = b.build(); tx.sign(src)
    if sponsor:
        tx = TransactionBuilder.build_fee_bump_transaction(sponsor.public_key, 200, tx, PASS); tx.sign(sponsor)
    r = server.submit_transaction(tx)
    return {"hash": r["hash"], "ledger": r["ledger"], "source": src.public_key, "fee_source": (sponsor or src).public_key, "fee_bump": bool(sponsor)}

K = lambda: Keypair.random()
a_target, a_funders, a_payers = K(), [K() for _ in range(4)], [K() for _ in range(4)]
b_funder, b_target, b_payer, b_sponsor = K(), K(), K(), K()
t0 = now() - timedelta(minutes=1)
for k in [a_target, *a_funders, b_funder, b_sponsor]: fund(k)
for f, p in zip(a_funders, a_payers):      # each payer has its own, different funder
    t = TransactionBuilder(server.load_account(f.public_key), PASS, base_fee=100).append_create_account_op(p.public_key, "1000").set_timeout(60).build(); t.sign(f); server.submit_transaction(t)
# B: the funder creates both the target and the payer (one controlling funder); payer then pays the target.
tx = TransactionBuilder(server.load_account(b_funder.public_key), PASS, base_fee=100)
tx.append_create_account_op(b_target.public_key, "100").append_create_account_op(b_payer.public_key, "1000")
tx = tx.set_timeout(60).build(); tx.sign(b_funder); setup = server.submit_transaction(tx)
refs = {"A": [], "B": []}
for p in a_payers:
    refs["A"].append(send(p, a_target)); time.sleep(0.4)
for _ in range(P):
    refs["B"].append(send(b_payer, b_target, b_sponsor)); time.sleep(0.4)
time.sleep(8)
t1 = now() - timedelta(seconds=3)   # the period must end in the past, or the run is partial by design

import httpx
c = httpx.Client(base_url=base, timeout=90)
results, summary = {}, {"synthetic": True, "note": "Synthetic Testnet data created by this script; not observations of any real target.",
                         "window": [iso(t0), iso(t1)], "setup_transaction_B": setup["hash"], "transactions": refs, "targets": {}}
for name, target in (("A", a_target), ("B", b_target)):
    body = {"network": "testnet", "target": target.public_key, "start": iso(t0), "end": iso(t1), "asset": {"type": "native"}, "label": "SYNTHETIC DEMO DATA: throwaway Testnet accounts created for a demonstration; not a real project", "scenario": {"lock_days": "1"},
            "costs": {"base_fee_stroops_per_operation": 100, "annual_opportunity_rate": "0.05"}}
    aid = c.post("/analyses", json=body, headers={"Idempotency-Key": f"demo02-{target.public_key[:12]}"}).json()["id"]
    for _ in range(120):
        rec = c.get(f"/analyses/{aid}").json()
        if rec["status"] in ("complete", "partial", "failed"): break
        time.sleep(1)
    ev = c.get(f"/analyses/{aid}/evidence").json(); fi = c.get(f"/analyses/{aid}/findings").json()
    json.dump(rec, open(os.path.join(out, f"target_{name.lower()}_analysis.json"), "w"), indent=1, sort_keys=True)
    json.dump(ev, open(os.path.join(out, f"target_{name.lower()}_evidence.json"), "w"), indent=1, sort_keys=True)
    act = rec["result"]["observations"]["activity"]; sc = rec["result"]["scenario"]
    summary["targets"][name] = {"analysis_id": aid, "target": target.public_key, "status": rec["status"], "payments": act["payment_count"], "payers": act["distinct_payers"],
        "volume_stroops": act["volume_stroops"], "top_payer_share": act.get("top_payer_share"), "estimated_total_stroops": sc["estimated_total_stroops"],
        "findings": [f["id"] if "id" in f else f.get("kind") for f in fi["findings"]], "evidence_hash": ev["integrity"]["hash"]}
json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1, sort_keys=True)
print(json.dumps(summary["targets"], indent=1))
