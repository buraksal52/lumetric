"""CONTRACT-04 live check on TESTNET: real analysis -> POST /campaigns/{id}/attest -> claim; plus rejection cases.
Usage (backend venv, from backend/): python ../demo/scripts/contract04_live.py CONTRACT_ID NATIVE_SAC_ID CREATOR_SECRET_ENV_VAR TARGET START END
Attestor and beneficiary are throwaway keys generated in memory (friendbot funded); the attestor secret is set only in this
process environment and is never printed or stored. The creator secret is read from the named env var.
"""
import json, os, sys, time, urllib.request
from datetime import datetime
from fastapi.testclient import TestClient
from stellar_sdk import Keypair, SorobanServer, scval
sys.path.insert(0, ".")
from app.main import create_app
from app.storage.repository import InMemoryRepository
from app.stellar.contract_client import COST_UNIT, ContractError, RewardGateClient

cid, native, var, target, start, end = sys.argv[1:7]
creator = Keypair.from_secret(os.environ[var])
attestor, beneficiary = Keypair.random(), Keypair.random()
UA = {"User-Agent": "curl/8"}
for k in (attestor, beneficiary):
    urllib.request.urlopen(urllib.request.Request(f"https://friendbot.stellar.org/?addr={k.public_key}", headers=UA), timeout=60).read()
TOKEN = "live-" + Keypair.random().public_key[:12]
os.environ.update(ATTEST_API_TOKEN=TOKEN, ATTESTOR_SECRET_KEY=attestor.secret, REWARD_GATE_CONTRACT_ID=cid)
unix = lambda s: int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
ps, pe = unix(start), unix(end)
gate = RewardGateClient(SorobanServer("https://soroban-testnet.stellar.org"), cid)
campaign = int(time.time())
POLICY = b"\x07" * 32
REWARD = 5000

args = [scval.to_uint64(campaign), scval.to_address(creator.public_key), scval.to_address(target), scval.to_address(beneficiary.public_key),
        scval.to_address(native), scval.to_int128(REWARD), scval.to_uint64(ps), scval.to_uint64(pe), scval.to_uint64(int(time.time()) + 3600),
        scval.to_address(attestor.public_key), scval.to_bytes(POLICY), scval.to_string("controlled_target@0.2.0"), scval.to_symbol(COST_UNIT)]
print("create campaign   ", gate.invoke(creator, "create_campaign", args))

c = TestClient(create_app(repo=InMemoryRepository()))
body = {"network": "testnet", "target": target, "start": start, "end": end, "asset": {"type": "native"}, "scenario": {"lock_days": "1"},
        "costs": {"base_fee_stroops_per_operation": 100, "annual_opportunity_rate": "0.05"}}
aid = c.post("/analyses", json=body).json()["id"]
for _ in range(90):
    rec = c.get(f"/analyses/{aid}").json()
    if rec["status"] in ("complete", "partial", "failed"):
        break
    time.sleep(1)
print("analysis          ", rec["status"], rec["result"]["scenario"]["estimated_total_stroops"])
req = {"analysis_id": aid, "policy_hash": POLICY.hex(), "expires_at": int(time.time()) + 1800}
r = c.post(f"/campaigns/{campaign}/attest", json=req)
print("attest no token   ", r.status_code)
r = c.post(f"/campaigns/{campaign}/attest", json=req, headers={"Authorization": f"Bearer {TOKEN}"})
print("attest authorized ", r.status_code, r.json().get("tx_hash"), r.json().get("cost_stroops"))
assert r.status_code == 200, r.text
r2 = c.post(f"/campaigns/{campaign}/attest", json=req, headers={"Authorization": f"Bearer {TOKEN}"})
print("attest duplicate  ", r2.status_code, r2.json()["detail"]["stage"])
assert r2.status_code == 502
r3 = c.post(f"/campaigns/{campaign}/attest", json=dict(req, policy_hash="08" * 32), headers={"Authorization": f"Bearer {TOKEN}"})
print("attest wrong policy", r3.status_code, r3.json()["detail"]["stage"] if r3.status_code == 502 else r3.json())
print("claim             ", gate.claim(beneficiary, campaign))
try:
    gate.claim(beneficiary, campaign)
    print("UNEXPECTED second claim success"); sys.exit(1)
except ContractError as e:
    print("second claim rejected:", e.stage)
print("secret in any response:", attestor.secret in json.dumps([r.text, r2.text, r3.text]))
