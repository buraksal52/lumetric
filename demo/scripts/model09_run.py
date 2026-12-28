"""MODEL-09: execute a second controlled_target plan on Stellar TESTNET, compare estimate with Horizon, and probe three limits.
Usage (backend venv): python demo/scripts/model09_run.py plan|run|compare
  plan    writes demo/experiments/model09-plan.json from the engine (no network); expected values are fixed BEFORE anything runs.
  run     funds throwaway accounts with friendbot, executes the plan, then runs the probes; writes model09-results.json.
  compare re-reads every transaction from Horizon and writes model09-comparison.json (independent fee sum).
Keys exist only in memory. Testnet only. One run proves nothing about a minimum or about other plans.
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timezone
from decimal import Decimal
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import Observations, ScenarioParameters, payment_amounts
from app.core.scenarios.result import evaluate_scenario
from app.schemas.analysis import Asset, Coverage

EXP = os.path.join(os.path.dirname(__file__), "..", "experiments")
PLAN, RES, CMP = (os.path.join(EXP, f) for f in ("model09-plan.json", "model09-results.json", "model09-comparison.json"))
H = "https://horizon-testnet.stellar.org"
UA = {"User-Agent": "curl/8"}
P, N, V, FEE = 7, 3, 2_500_000_000, 100     # illustrative observation: 7 payments, 3 payers, 250 XLM; fee = Testnet base fee
get = lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
xlm = lambda n: str((Decimal(n) / Decimal(10**7)).quantize(Decimal("0.0000001")))

def build_plan():
    obs = Observations(asset=Asset.native(), payment_count=P, unique_payers=N, volume_stroops=V)
    res = evaluate_scenario(obs, ScenarioParameters(lock_days=Decimal(1)),
                            CostParameters(base_fee_stroops_per_operation=FEE, annual_opportunity_rate=Decimal("0.05")), Coverage.COMPLETE)
    amounts = payment_amounts(P, V); floats = [max(amounts[j::N]) for j in range(N)]
    txs = []
    add = lambda k, s, d, a: txs.append({"seq": len(txs) + 1, "step_kind": k, "source": s, "destination": d, "amount_stroops": a, "expected_fee_stroops": FEE})
    for j in range(N): add("funding", "funder", f"payer{j}", floats[j])
    for i in range(P):
        add("payment", f"payer{i % N}", "target", amounts[i]); add("return", "target", f"payer{i % N}", amounts[i])
    for j in range(N): add("consolidation", f"payer{j}", "funder", floats[j])
    assert len(txs) == res.plan.total_operations
    return {"experiment": "MODEL-09", "network": "testnet", "scenario": res.scenario, "scenario_version": res.scenario_version,
            "observation_used": {"payment_count": P, "unique_payers": N, "volume_stroops": V, "note": "illustrative, not observed on a real target"},
            "parameters": {"base_fee_stroops_per_operation": FEE, "lock_days": "1", "annual_opportunity_rate": "0.05"},
            "expected": {"total_operations": res.plan.total_operations, "transactions": len(txs), "fee_stroops": res.plan.total_operations * FEE,
                         "locked_capital_stroops": res.plan.locked_capital_stroops, "estimated_total_stroops": res.estimated_total_stroops,
                         "components": {c.name: c.amount_stroops for c in res.costs.components}},
            "expected_probes": {"batching": "one transaction with 3 payment operations is charged 3 x 100 = 300 stroops",
                                "operation_limit": "a transaction with 101 operations is rejected before inclusion (limit is 100)",
                                "reserve": "create_account funding a new account with 0.5 XLM (below the 1 XLM minimum balance of two base reserves) fails with op_low_reserve"},
            "transactions": txs, "recorded_before_execution": True}

def cmd_plan():
    json.dump(build_plan(), open(PLAN, "w"), indent=1, sort_keys=True); print(json.dumps(json.load(open(PLAN))["expected"], indent=1))

def cmd_run():
    from stellar_sdk import Asset as A, Keypair, Network, Server, TransactionBuilder
    plan = json.load(open(PLAN)); server = Server(H)
    roles = ["funder", "target"] + [f"payer{j}" for j in range(N)] + ["probe"]
    keys = {r: Keypair.random() for r in roles}
    out = {"experiment": "MODEL-09", "network": "testnet", "started_at": datetime.now(timezone.utc).isoformat(),
           "accounts": {r: k.public_key for r, k in keys.items()}, "transactions": [], "probes": {}, "outcome": None}
    for r, k in keys.items():
        urllib.request.urlopen(urllib.request.Request(f"https://friendbot.stellar.org/?addr={k.public_key}", headers=UA), timeout=60).read()
    def submit(src, ops, base_fee=100):
        b = TransactionBuilder(server.load_account(keys[src].public_key), Network.TESTNET_NETWORK_PASSPHRASE, base_fee=base_fee)
        for o in ops: o(b)
        tx = b.set_timeout(60).build(); tx.sign(keys[src]); return server.submit_transaction(tx)
    pay = lambda d, a: (lambda b: b.append_payment_op(keys[d].public_key, A.native(), xlm(a)))
    failed = False
    for t in plan["transactions"]:
        rec = {"seq": t["seq"], "kind": t["step_kind"], "source": t["source"], "destination": t["destination"]}
        try:
            r = submit(t["source"], [pay(t["destination"], t["amount_stroops"])]); rec.update(hash=r["hash"], successful=r.get("successful"))
        except Exception as e:  # noqa: BLE001
            rec.update(successful=False, error=f"{type(e).__name__}: {str(e)[:300]}"); failed = True
        out["transactions"].append(rec)
        if failed: break
        time.sleep(0.4)
    # probe 1: batching - one transaction, 3 operations
    try:
        r = submit("probe", [pay("target", 10_000_000)] * 3); out["probes"]["batching"] = {"hash": r["hash"], "successful": r.get("successful"), "operations": 3}
    except Exception as e:  # noqa: BLE001
        out["probes"]["batching"] = {"error": f"{type(e).__name__}: {str(e)[:300]}"}
    # probe 2: 101 operations
    try:
        r = submit("probe", [pay("target", 1)] * 101); out["probes"]["operation_limit"] = {"unexpected_success": True, "hash": r["hash"]}
    except Exception as e:  # noqa: BLE001
        out["probes"]["operation_limit"] = {"operations": 101, "rejected": True, "rejected_by": "stellar_sdk (client side, before any network call)" if isinstance(e, ValueError) else "network",
                                            "error": f"{type(e).__name__}: {str(e)[:200]}", "network_rejection_tested": not isinstance(e, ValueError)}
    # probe 3: create_account below the base reserve (0.5 XLM)
    try:
        r = submit("probe", [lambda b: b.append_create_account_op(Keypair.random().public_key, "0.5")]); out["probes"]["reserve"] = {"unexpected_success": True, "hash": r["hash"]}
    except Exception as e:  # noqa: BLE001
        out["probes"]["reserve"] = {"rejected": True, "result_codes": (getattr(e, "extras", None) or {}).get("result_codes"), "error": type(e).__name__}
    out["finished_at"] = datetime.now(timezone.utc).isoformat()
    out["outcome"] = "COMPLETE" if not failed and len(out["transactions"]) == len(plan["transactions"]) else "PARTIAL_OR_FAILED"
    json.dump(out, open(RES, "w"), indent=1, sort_keys=True); print(out["outcome"], json.dumps(out["probes"], indent=1)[:1500])

def cmd_compare():
    plan, res = json.load(open(PLAN)), json.load(open(RES))
    rows, fee, ops, bad = [], 0, 0, []
    for t, r in zip(plan["transactions"], res["transactions"]):
        tx = get(f"{H}/transactions/{r['hash']}"); op = get(f"{H}/transactions/{r['hash']}/operations")["_embedded"]["records"][0]
        row = {"seq": t["seq"], "kind": t["step_kind"], "hash": r["hash"], "ledger": tx["ledger"], "successful": tx["successful"], "expected_fee": FEE,
               "observed_fee": int(tx["fee_charged"]), "operation_count": tx["operation_count"], "amount_stroops": int(Decimal(op["amount"]) * 10**7),
               "expected_amount_stroops": t["amount_stroops"]}
        fee += row["observed_fee"]; ops += row["operation_count"]
        if not tx["successful"] or row["observed_fee"] != FEE or row["amount_stroops"] != t["amount_stroops"] or tx["operation_count"] != 1: bad.append(row)
        rows.append(row)
    probes = {}
    b = res["probes"].get("batching", {})
    if b.get("hash"):
        tx = get(f"{H}/transactions/{b['hash']}"); probes["batching"] = {"hash": b["hash"], "ledger": tx["ledger"], "operation_count": tx["operation_count"], "fee_charged": int(tx["fee_charged"]), "expected_fee": 300, "matches_expected": int(tx["fee_charged"]) == 300 and tx["operation_count"] == 3}
    probes["operation_limit"] = res["probes"].get("operation_limit"); probes["reserve"] = res["probes"].get("reserve")
    e = plan["expected"]
    out = {"experiment": "MODEL-09", "expected": e,
           "observed": {"fee_stroops": fee, "operations": ops, "transactions_successful": sum(r["successful"] for r in rows)},
           "differences": {"fee_stroops": fee - e["fee_stroops"], "operations": ops - e["total_operations"], "mismatched_transactions": len(bad)},
           "mismatches": bad, "transactions": rows, "probes": probes,
           "note": "Only fees and operation counts are observable on chain; opportunity cost has no on-chain counterpart. One run on Testnet; no minimum or generalization is claimed."}
    json.dump(out, open(CMP, "w"), indent=1, sort_keys=True); print(json.dumps({k: out[k] for k in ("observed", "differences")}), json.dumps(probes)[:1500])

{"plan": cmd_plan, "run": cmd_run, "compare": cmd_compare}[sys.argv[1]]()
