"""EXP-02: execute demo/experiments/exp-01-plan.json on Stellar TESTNET and record the outcome.
Usage (backend venv): python demo/scripts/exp_execute.py [PLAN_JSON] [RESULTS_JSON]
Four throwaway accounts are generated in memory and funded by friendbot; secret keys are never printed or stored.
Stops at the first failed transaction and records it as failed. Testnet only.
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

here = os.path.dirname(__file__)
plan_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "experiments", "exp-01-plan.json")
out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "..", "experiments", "exp-02-results.json")
plan = json.load(open(plan_path))
assert plan["network"] == "testnet"
HORIZON = "https://horizon-testnet.stellar.org"
server = Server(HORIZON)
UA = {"User-Agent": "curl/8"}

keys = {r: Keypair.random() for r in ("funder", "payer0", "payer1", "target")}
result = {"experiment": "EXP-02", "network": "testnet", "horizon": HORIZON, "plan_file": os.path.basename(plan_path),
          "started_at": datetime.now(timezone.utc).isoformat(), "accounts": {r: k.public_key for r, k in keys.items()},
          "funding": [], "transactions": [], "outcome": None}

try:
    for r, k in keys.items():
        resp = urllib.request.urlopen(urllib.request.Request(f"https://friendbot.stellar.org/?addr={k.public_key}", headers=UA), timeout=60)
        j = json.load(resp)
        result["funding"].append({"role": r, "friendbot_tx": j.get("hash") or j.get("id")})
except Exception as e:  # noqa: BLE001
    result["outcome"] = f"BLOCKED: friendbot failed: {type(e).__name__}: {e}"
    json.dump(result, open(out_path, "w"), indent=1, sort_keys=True)
    print(result["outcome"]); sys.exit(2)

def stroops_to_str(n):
    return str((Decimal(n) / Decimal(10**7)).quantize(Decimal("0.0000001")))

failed = False
for t in plan["transactions"]:
    src = keys[t["source"]]
    rec = {"seq": t["seq"], "step_kind": t["step_kind"], "source": t["source"], "destination": t["destination"], "amount_stroops": t["amount_stroops"]}
    try:
        acc = server.load_account(src.public_key)
        tx = (TransactionBuilder(acc, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
              .append_payment_op(keys[t["destination"]].public_key, Asset.native(), stroops_to_str(t["amount_stroops"]))
              .set_timeout(60).build())
        tx.sign(src)
        r = server.submit_transaction(tx)
        rec.update(hash=r["hash"], successful=r.get("successful"), ledger=r.get("ledger"))
    except Exception as e:  # noqa: BLE001
        rec.update(successful=False, error=f"{type(e).__name__}: {str(e)[:200]}")
        failed = True
    result["transactions"].append(rec)
    if failed:
        break
    time.sleep(0.5)

# observed facts from Horizon, per transaction
for rec in result["transactions"]:
    if rec.get("hash"):
        for attempt in range(5):
            try:
                tx = json.load(urllib.request.urlopen(urllib.request.Request(f"{HORIZON}/transactions/{rec['hash']}", headers=UA), timeout=30))
                rec.update(fee_charged_stroops=int(tx["fee_charged"]), max_fee_stroops=int(tx["max_fee"]), operation_count=tx["operation_count"],
                           created_at=tx["created_at"], horizon_successful=tx["successful"])
                break
            except Exception as e:  # noqa: BLE001
                rec["lookup_error"] = f"{type(e).__name__}: {e}"; time.sleep(1.5)
result["finished_at"] = datetime.now(timezone.utc).isoformat()
ok = not failed and len(result["transactions"]) == len(plan["transactions"]) and all(t.get("horizon_successful") for t in result["transactions"])
result["outcome"] = "COMPLETE: all planned transactions succeeded" if ok else "PARTIAL_OR_FAILED: see transactions"
json.dump(result, open(out_path, "w"), indent=1, sort_keys=True)
print(result["outcome"], "|", sum(1 for t in result["transactions"] if t.get("horizon_successful")), "of", len(plan["transactions"]), "succeeded")
