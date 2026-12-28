"""EXP-01: turn the controlled_target engine's plan into an explicit, ordered Testnet transaction list. No network access.
Usage (from repo root, backend venv): python demo/scripts/exp_plan.py [OUT_JSON]
Experiment: native asset, P=3 payments, N=2 payers, V=10 XLM, one operation per transaction. The expected operation count,
fees and estimate are computed here BEFORE anything is executed and stored in the plan file.
"""
import json, os, sys
from decimal import Decimal
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
from app.core.costs import CostParameters
from app.core.scenarios.controlled_target import Observations, ScenarioParameters, payment_amounts
from app.core.scenarios.result import evaluate_scenario
from app.schemas.analysis import Asset, Coverage

P, N, V = 3, 2, 100_000_000          # observation (illustrative; not taken from a real target)
FEE = 100                              # stroops per operation (Testnet base fee observed in ledger 6477208)
LOCK_DAYS, RATE = Decimal(1), Decimal("0.05")
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "experiments", "exp-01-plan.json")

obs = Observations(asset=Asset.native(), payment_count=P, unique_payers=N, volume_stroops=V)
res = evaluate_scenario(obs, ScenarioParameters(lock_days=LOCK_DAYS),
                        CostParameters(base_fee_stroops_per_operation=FEE, annual_opportunity_rate=RATE), Coverage.COMPLETE)
amounts = payment_amounts(P, V)
floats = [max(amounts[j::N]) for j in range(N)]

txs = []
def add(kind, source, dest, amount):
    txs.append({"seq": len(txs) + 1, "step_kind": kind, "source": source, "destination": dest, "amount_stroops": amount,
                "operations": 1, "expected_fee_stroops": FEE})
for j in range(N):
    add("funding", "funder", f"payer{j}", floats[j])
for i in range(P):                      # engine assumption: each payment is returned before that payer's next one
    add("payment", f"payer{i % N}", "target", amounts[i])
    add("return", "target", f"payer{i % N}", amounts[i])
for j in range(N):
    add("consolidation", f"payer{j}", "funder", floats[j])

kinds = {}
for t in txs:
    kinds[t["step_kind"]] = kinds.get(t["step_kind"], 0) + 1
engine_kinds = {s.kind.value: s.operation_count for s in res.plan.steps}
assert kinds == engine_kinds, (kinds, engine_kinds)                       # export matches the engine step by step
assert len(txs) == res.plan.total_operations
plan = {
    "experiment": "EXP-01", "network": "testnet", "asset": "native", "scenario": res.scenario, "scenario_version": res.scenario_version,
    "observation_used": {"payment_count": P, "unique_payers": N, "volume_stroops": V, "note": "illustrative values, not observed on a real target"},
    "parameters": {"base_fee_stroops_per_operation": FEE, "lock_days": str(LOCK_DAYS), "annual_opportunity_rate": str(RATE)},
    "preconditions": [
        "Testnet only; no real funds, no Mainnet.",
        "Four throwaway accounts (funder, payer0, payer1, target) created and funded by Testnet friendbot; keys exist only in memory during the run and are never stored.",
        "All accounts already hold far more XLM than the floats, so reserves are not a constraint (assumption payers_hold_fee_xlm).",
        "One operation per transaction; each transaction is signed and its fee paid by its source account.",
        "Native asset: no trustlines, no issuer flags; issued assets are out of scope.",
        "Each payment is returned before the same payer's next payment (assumption immediate_return); the executed order is therefore funding, then payment/return pairs, then consolidation.",
    ],
    "expected": {"total_operations": res.plan.total_operations, "transactions": len(txs),
                 "fee_stroops": res.plan.total_operations * FEE, "locked_capital_stroops": res.plan.locked_capital_stroops,
                 "estimated_total_stroops": res.estimated_total_stroops, "unit": res.unit,
                 "components": {c.name: c.amount_stroops for c in res.costs.components}},
    "transactions": txs,
    "recorded_before_execution": True,
    "limits": ["Testnet fees are not Mainnet fees.", "One working example does not show a minimum cost or cover other plans.",
               "The estimate's opportunity-cost and 'other' components have no on-chain counterpart and cannot be compared with fees."],
}
with open(out, "w") as f:
    json.dump(plan, f, indent=1, sort_keys=True)
print(json.dumps(plan["expected"], indent=1), "\nwritten:", out)
