"""DISC-03 experiment 4: Python -> Soroban RPC on Testnet (read-only, no keys, no funds).
Requires: pip install stellar-sdk
Steps: RPC health -> latest ledger -> simulate native-asset SAC balance() for a public account.
"""
import json, sys, urllib.request
from stellar_sdk import Asset, Network, SorobanServer, TransactionBuilder, Account, scval, Address
from stellar_sdk.soroban_rpc import SimulateTransactionResponse

RPC = "https://soroban-testnet.stellar.org"
HORIZON = "https://horizon-testnet.stellar.org"
PASS = Network.TESTNET_NETWORK_PASSPHRASE

srv = SorobanServer(RPC)
print("health:", srv.get_health().status)
print("latest ledger:", srv.get_latest_ledger().sequence)

_pos = [x for x in sys.argv[1:] if not x.startswith("--")]
holder = _pos[0] if _pos else "GAIPQXYCAOKKK6LADPYJ34SIIZX3B35IJUFBZJZ2QUWVM6JQOTFC6MLE"
with urllib.request.urlopen(f"{HORIZON}/accounts/{holder}", timeout=30) as r:
    seq = int(json.load(r)["sequence"])
cid = Asset.native().contract_id(PASS)
print("native SAC contract id:", cid)
tx = (TransactionBuilder(Account(holder, seq), PASS, base_fee=100)
      .append_invoke_contract_function_op(cid, "balance", [scval.to_address(Address(holder))])
      .set_timeout(60).build())
sim = srv.simulate_transaction(tx)
print("simulation error:", sim.error)
print("simulation result (raw XDR):", sim.results[0].xdr if sim.results else None)
print("min resource fee (stroops):", sim.min_resource_fee)

# ---- Experiment 4b (opt-in): submit a SAC transfer with throwaway Testnet keys (kept in memory only) ----
if "--submit" in sys.argv:
    import time
    from stellar_sdk import Keypair, Server
    a, b = Keypair.random(), Keypair.random()
    for kp in (a, b):  # Testnet friendbot only
        urllib.request.urlopen(urllib.request.Request(f"https://friendbot.stellar.org/?addr={kp.public_key}", headers={"User-Agent": "curl/8"}), timeout=60).read()  # default urllib UA is blocked (HTTP 403)
    acc = Server(HORIZON).load_account(a.public_key)
    tx = (TransactionBuilder(acc, PASS, base_fee=100)
          .append_invoke_contract_function_op(cid, "transfer", [
              scval.to_address(Address(a.public_key)), scval.to_address(Address(b.public_key)), scval.to_int128(10_000_000)])
          .set_timeout(60).build())
    tx = srv.prepare_transaction(tx)  # simulate + attach footprint/resource fee
    tx.sign(a)
    sent = srv.send_transaction(tx)
    print("send status:", sent.status, "hash:", sent.hash)
    for _ in range(20):
        res = srv.get_transaction(sent.hash)
        if res.status.name != "NOT_FOUND":
            break
        time.sleep(1.5)
    print("final status:", res.status.name)
    print("explorer:", f"{HORIZON}/transactions/{sent.hash}")
