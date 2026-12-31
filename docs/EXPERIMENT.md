# Lumetric — Testnet scenario experiment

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

## Execution record (EXP-02)

Run on Stellar Testnet (Horizon `https://horizon-testnet.stellar.org`), window 2026-12-27T22:46:20Z–22:47:43Z UTC, four throwaway friendbot-funded accounts. All 10 transactions succeeded in ledgers 6477590–6477599. Transaction ids, ledgers and per-transaction Horizon facts: `demo/experiments/exp-02-results.json`. Any transaction can be opened as `https://horizon-testnet.stellar.org/transactions/<hash>`.

## Comparison with the expectation (EXP-03)

Produced by `demo/scripts/exp_compare.py`, which re-fetches every transaction and its operation from Horizon (output `demo/experiments/exp-03-comparison.json`).

| Item | Expected (before run) | Observed on Testnet | Difference |
|---|---|---|---|
| Operations / transactions | 10 / 10 | 10 / 10, all successful | 0 |
| Fees (`fee_charged`) | 1,000 stroops (10 × 100) | 1,000 stroops (100 each) | 0 |
| Operation types, sources, destinations, amounts | per plan | all 10 matched the plan | 0 mismatches |
| Sum of account balance changes | −1,000 (fees only, all principal returned) | −1,000 (funder −200, payer0 −300, payer1 −200, target −300) | 0 |
| Opportunity cost (9,132 stroops) | not observable | not observable | cannot be compared |

Explanation of the zero difference: every transaction held one operation and Testnet charged the base fee without surge, so `fee_charged` equalled the bid. The balance check assumes each account started with exactly 10,000 XLM from friendbot; it held, but it is an assumption of the check, not an independent measurement.

What this does and does not show: this one example (native asset, 3 payments, 2 payers, one operation per transaction) ran as planned and its fees matched the engine's fee component on Testnet. It does not validate the plan for any analyzed target, does not cover issued assets, trustlines, new-account reserves, larger scale, surge pricing, rate limits or Mainnet, and gives no minimum cost. Testnet fees are not Mainnet fees. Feasibility items other than this example stay `unverified`.

## Follow-up probes for the sponsored-fee and new-account plans (2026-12-31)

A separate, single Testnet run (`demo/scripts/model05_07_probe.py`, results `demo/experiments/model05_07-results.json`) checked two assumptions of MODEL-05/06 with throwaway accounts, with expectations written first. A fee-bump wrapper charged the sponsor 200 stroops for one single-operation transaction at base fee 100. An account created with exactly 1 XLM could not merge back with its own fee (`tx_insufficient_balance`) but could with a one-fee buffer or with the fee paid by the funder. This is not part of the EXP-01..03 plan and proves nothing beyond those conditions; see METHODOLOGY section 40.
