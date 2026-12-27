"""DISC-03 experiment 4c: Python -> custom Soroban contract (reward_gate.ping) on Testnet.
Usage: python3 disc03_custom_contract.py CONTRACT_ID SOURCE_SECRET_ENV_VAR_NAME
The secret is read from the named environment variable and never printed or stored.
"""
import os, sys, time
from stellar_sdk import Keypair, Network, SorobanServer, TransactionBuilder, scval, xdr

cid, var = sys.argv[1], sys.argv[2]
kp = Keypair.from_secret(os.environ[var])
srv = SorobanServer("https://soroban-testnet.stellar.org")
acc = srv.load_account(kp.public_key)
tx = (TransactionBuilder(acc, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
      .append_invoke_contract_function_op(cid, "ping", [scval.to_uint32(41)]).set_timeout(60).build())
tx = srv.prepare_transaction(tx)
tx.sign(kp)
sent = srv.send_transaction(tx)
print("send:", sent.status, sent.hash)
for _ in range(20):
    r = srv.get_transaction(sent.hash)
    if r.status.name != "NOT_FOUND":
        break
    time.sleep(1.5)
print("final:", r.status.name)
if r.status.name == "SUCCESS":
    meta = xdr.TransactionMeta.from_xdr(r.result_meta_xdr)
    print("return value:", scval.from_uint32(meta.v4.soroban_meta.return_value))  # TransactionMeta v4 on this network
