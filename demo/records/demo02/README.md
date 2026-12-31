# DEMO-02: two synthetic Testnet targets with the same volume (regenerated 2026-12-31)

**SYNTHETIC DEMO DATA.** Every account here is a throwaway Stellar Testnet key created by `demo/scripts/demo02_two_targets.py`
and held in memory only. Nothing below says anything about a real project, person or payment. The same label is stored with each
analysis (`label` in the request, shown on the report and inside the evidence input).

This is the second generation of the records. The first generation (2026-12-28, other accounts, evidence version 1.2) is kept unchanged in
`demo/records/demo02_archive_2026-12-28/`; it was not replaced. The data here was created on 2026-12-31 with new accounts funded by Friendbot
and analysed by the code of that day (evidence 1.6, findings 2.1, scenario 0.2.0).

Both targets received 4 payments of 25 XLM, 100 XLM in total, in the window 2026-12-31T11:16:03Z → 2026-12-31T11:18:49Z.

| | Target A, independent payers | Target B, one payer with sponsored fees |
|---|---|---|
| Target address | `GCAO5YFFKT2FKOT2BK5TZQ3HYUIEHETACMJEKW5M5RFBV23Y4BF2TISD` | `GAC6MRKUYL6USLU2WTH2JGR7P7WUGAZ4EWWFZ73V5VAJ3R6CX7KVNE2A` |
| Payer addresses | 4 (each created by its own funder) | 1 |
| Fees | each payer paid its own | one sponsor account paid all 4 (fee-bump transactions, 800 stroops charged) |
| Flagged findings | none | largest payer supplied 100% of the volume |
| Scenario estimate (controlled target, 100 stroops, 5%, 1 day) | 138586 stroops | 35247 stroops |
| Evidence hash (SHA-256 of the canonical evidence) | `63db74d4e139cd8f43f5a11cf67d6e1bdd023bd985f6fb59cdc84b6427ecbe5d` | `9f56ad19cca569ce6cdda51cd080dc77836ded25f8df9d7c54626374770aec0f` |

The same volume gives different reports because the structure differs: the estimate scales with the number of payer accounts the plan has to fund, and the
concentration finding fires for B only. These numbers describe the synthetic setup; they do not show that B is "fake" and A is not, and an estimate is not a
minimum cost.

Transactions (Testnet, read them on Horizon; `https://horizon-testnet.stellar.org/transactions/<hash>`):

- Setup of B (creates the target and the payer): `d1526eda4ed49e0e5bbbba93164229f716cfb08a243f9dd73e08518bce1bc18a`
- A, 4 payments: `edcf509db62319c8378d486a8baa21bde5653f3d2e317c6da69567375bdf78d9`, `37b727a4a75e922e8a87fabfc419e7a21a6b27f0e8fa392cb329bb515b7abdd9`, `473a7c1259006962754dafcf08196103acc38725a56617f721b92c6dd61b6aee`, `a8f55c915c60fb62c22ecae660c00a406a1f85457f2f19c00808141e21439a2d`
- B, 4 fee-bump payments: `20eca1f853a85a9e676fc47bdb80f21c63a556b930d4d8cd3462868e26faf40b`, `c20aa039b5926c976c43f7a1efae71b9b596a32d32f039faf9ceee0a250a67e8`, `30e99766038e7dff8b9d0b824884734a175a5d6971bf2ea8654f302caf3a2c2c`, `81a53382e0981bce421e86db3257e1a72eb93824a4c2177028c6910c466e6d01`

Files: `target_[ab]_analysis.json` (the stored analysis), `target_[ab]_evidence.json` (the evidence file as served on the day), `summary.json`.
Testnet is reset from time to time; if these accounts are gone later, the records here still describe what was collected on the day. Load them without
network access with `demo/scripts/load_recorded.py` (see `docs/DEMO.md`).
