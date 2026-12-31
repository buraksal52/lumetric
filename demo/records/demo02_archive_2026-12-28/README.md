> **Archive (2026-12-28).** Kept unchanged as the first generation of DEMO-02; the current records are in `demo/records/demo02/` (regenerated 2026-12-31 with new accounts). Evidence version 1.2.

# DEMO-02: two synthetic Testnet targets with the same volume

**SYNTHETIC DEMO DATA.** Every account here is a throwaway Stellar Testnet key created by `demo/scripts/demo02_two_targets.py`
and held in memory only. Nothing below says anything about a real project, person or payment. The same label is stored with each
analysis (`label` in the request, shown on the report and inside the evidence input).

Both targets received 4 payments of 25 XLM, 100 XLM in total, in the window 2026-12-28T15:51:17Z → 2026-12-28T15:54:03Z.

| | Target A, independent payers | Target B, one payer with sponsored fees |
|---|---|---|
| Payer addresses | 4 (each created by its own funder) | 1 |
| Fees | each payer paid its own | one sponsor account paid all 4 (fee-bump transactions) |
| Flagged findings | none | largest payer supplied 100% of the volume |
| Scenario estimate (controlled target, 100 stroops, 5%, 1 day) | 138586 stroops | 35247 stroops |
| Evidence hash | `1639d86d3cb46d9a5a4fc4726b596b96bc4e956e25348017c25733d67e355fab` | `7fee642f3b789d1e0bd2282b06d97bfc79bebd0c63081e263cf864da24aae00f` |

The same volume gives different reports because the structure differs: the estimate scales with the number of payer accounts the
plan has to fund, and the concentration finding fires for B only. These numbers describe the synthetic setup; they do not show that
B is "fake" and A is not, and an estimate is not a minimum cost. The fee-bump sponsorship of B is visible in the evidence
(`relationships.fee_payers`: 4 fee-bump transactions, 800 stroops charged) but raises no separate finding with a single payer address.
The contract and attestation flow is not part of this demo (it was exercised separately in CONTRACT-04).

## Reproduce

```
cd backend && python -m uvicorn app.main:app --port 8000        # backend venv
python demo/scripts/demo02_two_targets.py http://localhost:8000 demo/records/demo02
```
Each run creates new accounts, so addresses and evidence hashes differ between runs; the counts, findings and estimates repeat
(checked on a second run). `summary.json`, `target_*_analysis.json` and `target_*_evidence.json` are the recorded outputs of this run.
The recording `demo/screens/demo02-two-targets.gif` comes from `demo02_record.mjs` and `demo02_gif.py` (headless Chrome frames).

## Transaction references (resolve on https://horizon-testnet.stellar.org/transactions)

Target A:
- 3d92d2eb96e33615935a205300c0131400574535f8b380917b7cc5a97e01f213 (ledger 6489908, fee paid by `GDEV3SKC…`)
- 19bbd19084452e7f216a25d938b3d6f61094a7294ec7dbcfbd6ee7e5d9cb5460 (ledger 6489909, fee paid by `GBQ4ZBC7…`)
- 13d1d660cb0c75432ab78d169e34fe44f06e2c515bbe754188e8be1d85a1d3cf (ledger 6489910, fee paid by `GB67G6HN…`)
- eb385c4ec0954263c53c862728a08a0c1abe764d1e2b694ed309529d9a701dd3 (ledger 6489911, fee paid by `GBGWKJLP…`)

Target B (setup transaction `0c60a41f6d5d27e3d4a7c49efa9c3e8c71ed7e8ff4c6166aa0d78ecf2b3771b7` created the target and the payer):
- f6f4a5a00772ea87926f172a0a056be47e6bf5d88da2855e4114d35872be6e5c (ledger 6489912, fee paid by `GAKC3IOH…`, fee-bump)
- 76ab8c4df406727fdf97f032b55a2cee66b2234d7d7bb2e91fe514c836303d6f (ledger 6489913, fee paid by `GAKC3IOH…`, fee-bump)
- fa4b1efa91a2d0d5acc15a6442a58e3e40406d2790275767c116098333e97c70 (ledger 6489914, fee paid by `GAKC3IOH…`, fee-bump)
- 3226133862c2fd9e8f8e16c0e29f4998e9e33266b5a7930f13ae0b2d64949c31 (ledger 6489915, fee paid by `GAKC3IOH…`, fee-bump)
