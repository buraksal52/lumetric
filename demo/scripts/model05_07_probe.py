"""MODEL-05/06 feasibility probes on Stellar TESTNET (the notes of those tasks said these were untested).
Usage (backend venv): python demo/scripts/model05_07_probe.py
Expectations are written down before anything runs and are stored with the results. Keys exist only in memory; the
output holds public keys and transaction hashes only. Testnet only; one run proves nothing about Mainnet or about a minimum.
  A. fee sponsorship: an inner payment signed by account A is wrapped in a fee-bump paid by account S. Expect Horizon to show
     fee_account == S for the wrapper and S's balance to fall by the fee while A's falls only by the payment amount.
  B. new account: create_account with exactly 1 XLM (two base reserves) succeeds; account_merge of that account is then probed with its own fee,
     with a fee buffer and with the fee paid by the funder (see the comment in the code).
"""
import json, os, time, urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from stellar_sdk import Account, Asset, Keypair, Network, Server, TransactionBuilder

H = "https://horizon-testnet.stellar.org"
UA = {"User-Agent": "curl/8"}
OUT = os.path.join(os.path.dirname(__file__), "..", "experiments", "model05_07-results.json")
EXPECT = {
    "A_fee_bump": "wrapper fee_account is the sponsor; fee_charged for 1 inner operation + wrapper = 200 stroops at base fee 100 (2 x 100); "
                  "sponsor balance falls by exactly fee_charged; payer balance falls by exactly the payment amount",
    "B_create_account_1xlm": "succeeds; new account balance is 1.0000000 XLM",
    "B_merge_back": "(written before the first run) succeeds; funder gets back the new account's balance minus the operation fee; the account is gone from Horizon. NOT MET for an account holding exactly 1 XLM: see B_merge_* entries",
}
get = lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
bal = lambda pk: next(Decimal(b["balance"]) for b in get(f"{H}/accounts/{pk}")["balances"] if b["asset_type"] == "native")
stroops = lambda d: int(d * 10**7)
server = Server(H)

def fund(k):
    urllib.request.urlopen(urllib.request.Request(f"https://friendbot.stellar.org/?addr={k.public_key}", headers=UA), timeout=60).read()

def build(src, ops):
    acc = server.load_account(src.public_key)
    b = TransactionBuilder(acc, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
    for o in ops: o(b)
    tx = b.set_timeout(60).build(); tx.sign(src); return tx

def main():
    a, s, f, n = (Keypair.random() for _ in range(4))
    for k in (a, s, f): fund(k)
    time.sleep(2)
    res = {"experiment": "MODEL-05/06 probes", "network": "testnet", "started_at": datetime.now(timezone.utc).isoformat(), "expected": EXPECT,
           "accounts": {"payer": a.public_key, "sponsor": s.public_key, "funder": f.public_key, "new_account": n.public_key}}
    # A. fee-bump
    a0, s0 = bal(a.public_key), bal(s.public_key)
    inner = build(a, [lambda b: b.append_payment_op(f.public_key, Asset.native(), "1.0000000")])
    fb = TransactionBuilder.build_fee_bump_transaction(s.public_key, 200, inner, Network.TESTNET_NETWORK_PASSPHRASE)
    fb.sign(s)
    r = server.submit_transaction(fb)
    time.sleep(2)
    tx = get(f"{H}/transactions/{r['hash']}")
    a1, s1 = bal(a.public_key), bal(s.public_key)
    res["A_fee_bump"] = {"hash": r["hash"], "ledger": r["ledger"], "fee_account": tx["fee_account"], "fee_charged": int(tx["fee_charged"]),
                         "inner_fee_account": tx.get("inner_transaction", {}).get("hash") and tx["source_account"],
                         "sponsor_balance_change_stroops": stroops(s1 - s0), "payer_balance_change_stroops": stroops(a1 - a0),
                         "ok": tx["fee_account"] == s.public_key and stroops(s1 - s0) == -int(tx["fee_charged"]) and stroops(a1 - a0) == -10_000_000}
    # B. new account with exactly two reserves, then merge back. A first run of this script (not saved, it stopped here) showed that the
    # merge of a 1.0000000 XLM account fails with tx_insufficient_balance, because the fee would take it below the minimum balance.
    # The merge is therefore probed in three ways: (1) exactly 1 XLM, own fee; (2) 1 XLM + 100 stroops, own fee; (3) exactly 1 XLM, fee paid by the funder (fee-bump).
    def failed(e):
        try: return e.extras["result_codes"]
        except Exception: return str(e)[:200]
    def merge_case(label, amount, via_fee_bump):
        k = Keypair.random()
        before = bal(f.public_key)
        r1 = server.submit_transaction(build(f, [lambda b: b.append_create_account_op(k.public_key, amount)])); time.sleep(2)
        mid = bal(f.public_key); created = bal(k.public_key)
        entry = {"create_hash": r1["hash"], "new_account_balance": str(created), "account": k.public_key}
        try:
            t = build(k, [lambda b: b.append_account_merge_op(f.public_key)])
            if via_fee_bump:
                t = TransactionBuilder.build_fee_bump_transaction(f.public_key, 200, t, Network.TESTNET_NETWORK_PASSPHRASE); t.sign(f)
            r2 = server.submit_transaction(t); time.sleep(2)
            tx2 = get(f"{H}/transactions/{r2['hash']}")
            try: get(f"{H}/accounts/{k.public_key}"); gone = False
            except Exception: gone = True
            entry.update(merged=True, merge_hash=r2["hash"], fee_charged=int(tx2["fee_charged"]), fee_account=tx2.get("fee_account"),
                         funder_change_after_create_stroops=stroops(bal(f.public_key) - mid), account_gone=gone)
        except Exception as e:
            entry.update(merged=False, result_codes=failed(e))
        res[label] = entry
    res["B_create_account_1xlm"] = {"expected_balance": "1.0000000"}
    merge_case("B_merge_exactly_1xlm_own_fee", "1.0000000", False)
    merge_case("B_merge_1xlm_plus_100_own_fee", "1.0000100", False)
    merge_case("B_merge_exactly_1xlm_fee_paid_by_funder", "1.0000000", True)
    res["B_create_account_1xlm"] = {"ok": res["B_merge_exactly_1xlm_own_fee"]["new_account_balance"] == "1.0000000"}
    res["B_merge_exactly_1xlm_own_fee"]["ok"] = res["B_merge_exactly_1xlm_own_fee"]["merged"] is False   # the observed refusal is the finding
    res["B_merge_1xlm_plus_100_own_fee"]["ok"] = bool(res["B_merge_1xlm_plus_100_own_fee"].get("merged")) and res["B_merge_1xlm_plus_100_own_fee"].get("account_gone")
    res["B_merge_exactly_1xlm_fee_paid_by_funder"]["ok"] = bool(res["B_merge_exactly_1xlm_fee_paid_by_funder"].get("merged")) and res["B_merge_exactly_1xlm_fee_paid_by_funder"].get("account_gone")
    res["outcome"] = "fee-bump, create_account(1 XLM) and the two merge variants that work behaved as listed; the exact-1-XLM merge with its own fee was refused (see entries)" if all(res[k]["ok"] for k in ("A_fee_bump", "B_create_account_1xlm", "B_merge_exactly_1xlm_own_fee", "B_merge_1xlm_plus_100_own_fee", "B_merge_exactly_1xlm_fee_paid_by_funder")) else "an expectation was NOT met; see the entries"
    json.dump(res, open(OUT, "w"), indent=1, sort_keys=True)
    print(json.dumps(res, indent=1, sort_keys=True))

main()
