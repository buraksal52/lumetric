"""HARD-04 (a, b): Testnet muxed-address and issued-asset analyses, end to end, against independently known expectations.
Usage (backend venv, run from backend/): python ../demo/scripts/hard04_live.py [OUT_JSON]
Throwaway accounts are generated in memory and funded by friendbot; secret keys are never printed or stored. Testnet only.
"""
import json, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from stellar_sdk import Asset, Keypair, MuxedAccount, Network, Server, TransactionBuilder
from app.main import create_app
from app.storage.repository import InMemoryRepository

out = sys.argv[1] if len(sys.argv) > 1 else "../demo/records/hard04_muxed_issued.json"
server = Server("https://horizon-testnet.stellar.org")
k = {r: Keypair.random() for r in ("issuer", "payer", "target")}
for kp in k.values():
    urllib.request.urlopen(urllib.request.Request(f"https://friendbot.stellar.org/?addr={kp.public_key}", headers={"User-Agent": "curl/8"}), timeout=60).read()
TST = Asset("TST", k["issuer"].public_key)
txs = []

def send(src, *ops):
    b = TransactionBuilder(server.load_account(src.public_key), Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
    for o in ops: o(b)
    tx = b.set_timeout(60).build(); tx.sign(src)
    r = server.submit_transaction(tx); txs.append({"hash": r["hash"], "ledger": r["ledger"], "successful": r["successful"]}); time.sleep(0.5)
    return r

t0 = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(seconds=5)
send(k["payer"], lambda b: b.append_change_trust_op(TST))
send(k["target"], lambda b: b.append_change_trust_op(TST))
send(k["issuer"], lambda b: b.append_payment_op(k["payer"].public_key, TST, "1000"))
send(k["payer"], lambda b: b.append_payment_op(k["target"].public_key, TST, "30"))                      # issued asset: 30 TST
muxed_dest = MuxedAccount(k["target"].public_key, 12345).account_muxed
send(k["payer"], lambda b: b.append_payment_op(muxed_dest, Asset.native(), "5"))                         # native, muxed destination
muxed_src = MuxedAccount(k["payer"].public_key, 777)
send(k["payer"], lambda b: b.append_payment_op(k["target"].public_key, Asset.native(), "2", source=muxed_src))  # native, muxed source
t1 = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(seconds=1)
time.sleep(3)  # the period must have ended before collection
assert all(t["successful"] for t in txs)

c = TestClient(create_app(repo=InMemoryRepository()))
def run(asset):
    body = {"network": "testnet", "target": k["target"].public_key, "start": t0.isoformat().replace("+00:00", "Z"),
            "end": t1.isoformat().replace("+00:00", "Z"), "asset": asset}
    r = c.post("/analyses", json=body); assert r.status_code == 202, r.text
    return c.get(f"/analyses/{r.json()['id']}").json()

native = run({"type": "native"})
issued = run({"type": "credit_alphanum4", "code": "TST", "issuer": k["issuer"].public_key})
def view(a):
    res = a["result"]; act = res["observations"]["activity"]
    return {"status": a["status"], "coverage": res["data_quality"]["coverage"], "payments": act["payment_count"], "payer_addresses": act["distinct_payers"],
            "volume_stroops": act["volume_stroops"], "excluded": res["observations"]["excluded"],
            "payers": sorted({o["payer"] for o in res["observations"]["operations"]}), "unsupported": res["data_quality"].get("unsupported")}
rec = {"network": "testnet", "accounts": {r: kp.public_key for r, kp in k.items()}, "transactions": txs, "period": [t0.isoformat(), t1.isoformat()],
       "expected": {"native": {"payments": 2, "payer_addresses": 1, "volume_stroops": 70000000}, "issued_TST": {"payments": 1, "payer_addresses": 1, "volume_stroops": 300000000}},
       "native": view(native), "issued_TST": view(issued)}
json.dump(rec, open(out, "w"), indent=1, sort_keys=True)
print(json.dumps({x: rec[x] for x in ("expected", "native", "issued_TST")}, indent=1))
