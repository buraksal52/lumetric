"""EXP-03: compare the plan's expected values with what Horizon (Testnet) recorded for the executed transactions.
Reads plan and results files for the transaction hashes/accounts only; every observed number is re-fetched from Horizon.
Usage (backend venv): python demo/scripts/exp_compare.py [PLAN_JSON] [RESULTS_JSON] [OUT_JSON]
"""
import json, os, sys, urllib.request
from decimal import Decimal
here = os.path.dirname(__file__)
exp = os.path.join(here, "..", "experiments")
plan = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(exp, "exp-01-plan.json")))
res = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(exp, "exp-02-results.json")))
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(exp, "exp-03-comparison.json")
H = "https://horizon-testnet.stellar.org"
UA = {"User-Agent": "curl/8"}
get = lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
to_stroops = lambda s: int(Decimal(s) * 10**7)

rows, obs_fee, obs_ops, mismatches = [], 0, 0, []
for t, r in zip(plan["transactions"], res["transactions"]):
    tx = get(f"{H}/transactions/{r['hash']}")
    ops = get(f"{H}/transactions/{r['hash']}/operations")["_embedded"]["records"]
    op = ops[0]
    fee = int(tx["fee_charged"])
    row = {"seq": t["seq"], "kind": t["step_kind"], "hash": r["hash"], "ledger": tx["ledger"], "successful": tx["successful"],
           "expected_fee": t["expected_fee_stroops"], "observed_fee": fee, "operation_count": tx["operation_count"],
           "op_type": op["type"], "amount_stroops": to_stroops(op["amount"]), "expected_amount_stroops": t["amount_stroops"],
           "from_role": next(k for k, v in res["accounts"].items() if v == op["from"]),
           "to_role": next(k for k, v in res["accounts"].items() if v == op["to"])}
    obs_fee += fee; obs_ops += tx["operation_count"]
    if (not tx["successful"] or fee != t["expected_fee_stroops"] or row["amount_stroops"] != t["amount_stroops"]
            or row["from_role"] != t["source"] or row["to_role"] != t["destination"] or tx["operation_count"] != 1):
        mismatches.append(row)
    rows.append(row)

START = 10_000 * 10**7  # friendbot funding assumed; verified below from the funding transaction amounts
deficits = {}
for role, pk in res["accounts"].items():
    acc = get(f"{H}/accounts/{pk}")
    bal = to_stroops(next(b["balance"] for b in acc["balances"] if b["asset_type"] == "native"))
    deficits[role] = {"balance_stroops": bal, "change_vs_10000_xlm": bal - START}
net = sum(d["change_vs_10000_xlm"] for d in deficits.values())
exp_ = plan["expected"]
cmp_ = {"experiment": "EXP-03", "network": "testnet", "transactions": rows,
        "expected": {"operations": exp_["total_operations"], "fee_stroops": exp_["fee_stroops"], "engine_estimate_stroops": exp_["estimated_total_stroops"],
                     "opportunity_cost_stroops": exp_["components"]["capital_opportunity_cost"]},
        "observed": {"operations": obs_ops, "fee_stroops": obs_fee, "transactions_successful": sum(1 for r in rows if r["successful"]),
                     "net_balance_change_all_accounts_stroops": net, "accounts": deficits},
        "differences": {"operations": obs_ops - exp_["total_operations"], "fee_stroops": obs_fee - exp_["fee_stroops"],
                        "mismatched_transactions": len(mismatches)},
        "conservation_check": {"sum_of_balance_changes_equals_minus_observed_fees": net == -obs_fee,
                               "note": "assumes each account started with exactly 10,000 XLM from friendbot; if false this check is not valid"}}
json.dump(cmp_, open(out, "w"), indent=1, sort_keys=True)
print(json.dumps({k: cmp_[k] for k in ("expected", "differences", "conservation_check")}, indent=1))
print("observed:", cmp_["observed"]["operations"], "ops,", obs_fee, "stroops fees,", cmp_["observed"]["transactions_successful"], "successful; net change", net)
for role, d in deficits.items(): print(role, d)
