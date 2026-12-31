"""CONTRACT-03 end-to-end on Testnet: create -> attest -> claim, policy rejection, refund, claim-after-refund.
Usage (from backend/ with the venv): python ../demo/scripts/contract03_e2e.py CONTRACT_ID NATIVE_SAC_ID CREATOR_SECRET_ENV_VAR
The creator secret is read from the named env var; attestor and beneficiary are fresh throwaway Testnet keys
generated in memory, funded by friendbot, never printed or stored. Testnet only. The cost is given directly here
(it is not derived from a live analysis); attestation_from_evidence is covered by unit tests.
"""
import json, os, sys, time, urllib.request
from stellar_sdk import Keypair, SorobanServer, scval
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
from app.stellar.contract_client import ContractError, RewardGateClient, COST_UNIT

cid, native, var = sys.argv[1:4]
creator = Keypair.from_secret(os.environ[var])
attestor, beneficiary = Keypair.random(), Keypair.random()
srv = SorobanServer("https://soroban-testnet.stellar.org")
gate = RewardGateClient(srv, cid)
HORIZON = "https://horizon-testnet.stellar.org"
UA = {"User-Agent": "curl/8"}


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA)))


def fund(pk):
    urllib.request.urlopen(urllib.request.Request(f"https://friendbot.stellar.org/?addr={pk}", headers=UA)).read()


def balance(pk):
    for b in get(f"{HORIZON}/accounts/{pk}")["balances"]:
        if b["asset_type"] == "native":
            return int(round(float(b["balance"]) * 10**7))


def expect_error(label, fn):
    try:
        h = fn()
    except ContractError as e:
        print(f"REJECTED  {label}: stage={e.stage} tx={e.tx_hash} :: {str(e)[:110]}")
        return
    print(f"UNEXPECTED SUCCESS {label}: {h}")
    sys.exit(1)


def create(cid_num, reward, deadline, ps, pe):
    args = [scval.to_uint64(cid_num), scval.to_address(creator.public_key), scval.to_address(creator.public_key),
            scval.to_address(beneficiary.public_key), scval.to_address(native), scval.to_int128(reward),
            scval.to_uint64(ps), scval.to_uint64(pe), scval.to_uint64(deadline), scval.to_address(attestor.public_key),
            scval.to_bytes(b"\x07" * 32), scval.to_string("controlled_target@0.2.0"), scval.to_symbol(COST_UNIT)]
    return gate.invoke(creator, "create_campaign", args)


def att(cid_num, cost, ps, pe, expires, unit=COST_UNIT):
    return {"campaign_id": cid_num, "target": creator.public_key, "period_start": ps, "period_end": pe,
            "model_version": "controlled_target@0.2.0", "policy_hash": b"\x07" * 32, "cost": cost, "unit": unit,
            "evidence_hash": b"\x09" * 32, "expires_at": expires}


fund(attestor.public_key); fund(beneficiary.public_key)
T = int(time.time()); ps, pe = T - 7200, T - 3600
base = T  # campaign ids derived from time so reruns do not collide
REWARD = 100_000

print("== A: create, mismatched attestation rejected, valid attestation, claim ==")
A = base
print("create A      ", create(A, REWARD, T + 3600, ps, pe))
expect_error("A attest wrong unit", lambda: gate.attest(attestor, att(A, 500_000, ps, pe, T + 3000, unit="USD")))
expect_error("A attest by non-attestor", lambda: gate.attest(beneficiary, att(A, 500_000, ps, pe, T + 3000)))
print("attest A      ", gate.attest(attestor, att(A, 500_000, ps, pe, T + 3000)))
expect_error("A duplicate attestation", lambda: gate.attest(attestor, att(A, 500_000, ps, pe, T + 3000)))
before = balance(beneficiary.public_key)
print("claim A       ", gate.claim(beneficiary, A))
after = balance(beneficiary.public_key)
print(f"beneficiary balance change (stroops, includes fee): {after - before} (reward {REWARD})")
expect_error("A duplicate claim", lambda: gate.claim(beneficiary, A))

print("== B: policy rejects reward above attested cost ==")
B = base + 1
print("create B      ", create(B, REWARD, T + 3600, ps, pe))
print("attest B      ", gate.attest(attestor, att(B, REWARD - 1, ps, pe, T + 3000)))
expect_error("B claim (reward > cost)", lambda: gate.claim(beneficiary, B))

print("== C: refund after deadline, then claim rejected ==")
C = base + 2
deadline = int(time.time()) + 70
print("create C      ", create(C, REWARD, deadline, ps, pe))
print("attest C      ", gate.attest(attestor, att(C, 500_000, ps, pe, deadline + 600)))
expect_error("C refund before deadline", lambda: gate.refund(creator, C))
while int(time.time()) <= deadline + 8:
    time.sleep(2)
print("refund C      ", gate.refund(creator, C))
expect_error("C claim after refund", lambda: gate.claim(beneficiary, C))
expect_error("C second refund", lambda: gate.refund(creator, C))
print("E2E COMPLETE")
