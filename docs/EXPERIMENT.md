# Cost-to-Fake — Testnet scenario experiment

Status: EXP-01 (plan) written before any execution. Execution and comparison are recorded in `BACKLOG.md` (EXP-02, EXP-03) and in the sections marked below once they exist. This document does not claim the plan works until those records say so.

## Purpose

Check that one small, controlled instance of the `controlled_target` plan can actually be carried out on Stellar **Testnet**, and compare the engine's expected operation count and fees with what the network recorded. It does not show a minimum cost, does not cover other plans, and Testnet fees are not Mainnet fees.

## Experiment definition (EXP-01)

- Network: Testnet only. Asset: native XLM. No real funds.
- Observation used: P = 3 payments, N = 2 payers, V = 10.0000000 XLM (illustrative; not taken from a real target).
- Parameters: fee 100 stroops per operation (Testnet base fee observed in ledger 6477208), lock_days 1, annual opportunity rate 0.05; other and external costs not provided (zero assumed, disclosed).
- Accounts: `funder`, `payer0`, `payer1`, `target`, all throwaway keys created in memory and funded by friendbot. Keys are never written anywhere.
- Transactions: one operation each, signed and paid by the source account. Order: 2 fundings (funder → payer, each payer's float = its largest payment), then 3 pairs of payment (payer → target) and return (target → payer), then 2 consolidations (payer → funder). The pairing follows the engine assumption `immediate_return`.
- Plan file: `demo/experiments/exp-01-plan.json`, produced by `demo/scripts/exp_plan.py` from the engine (no network). The script asserts that its per-kind operation counts equal the engine's steps.

## Expected values (recorded before execution)

| Item | Expected |
|---|---|
| Operations / transactions | 10 / 10 (funding 2, payment 3, return 3, consolidation 2) |
| Transaction fees | 10 × 100 = 1,000 stroops |
| Locked capital (recoverable floats) | 66,666,667 stroops (6.6666667 XLM) |
| Opportunity cost | 66,666,667 × 0.05 × 1 / 365 = 9,132 stroops (not an on-chain amount) |
| Engine estimate | 10,132 stroops = 0.0010132 XLM |

On chain, only the fees (1,000 stroops expected) and the operation count are observable. The opportunity-cost part has no on-chain counterpart.

## Preconditions and risks

- friendbot must be reachable (it rejects Python's default User-Agent; a generic one works). If it is not, the experiment stays BLOCKED.
- Fee surge on Testnet could raise `fee_charged` above the bid fee cap logic; any difference is recorded and explained, not adjusted.
- A failed transaction is recorded as failed; the experiment is then reported partial, not successful.
- Issued assets, trustlines, reserve effects of new accounts, rate limits and throughput are not exercised and stay `unverified` in the feasibility checklist.
