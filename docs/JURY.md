# Lumetric: path for judges, offline mode and narration

Written 2026-12-31. Every figure and hash below comes from files in this repository; nothing here was checked live unless it says so.

## What it is, in two sentences

Lumetric reads the payments a Stellar address received in a period and models what one stated, hypothetical plan reproducing selected metrics would cost under stated assumptions. It is decision support: the estimate is not a proven minimum, not a verdict about anyone, and an address is not a person.

## Fastest path (no network, about 3 minutes)

The recorded demo data loads into a local backend without contacting Stellar.

```bash
# terminal 1: backend with a fresh database
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn httpx pydantic stellar-sdk pytest
DATABASE_URL=sqlite:///./jury.db uvicorn app.main:app --port 8000

# terminal 2: load the recordings (standard library only; prints new ids and both hashes)
python3 demo/scripts/load_recorded.py http://localhost:8000

# terminal 3: dashboard
cd frontend && npm install && npm run dev      # http://localhost:5173/#/history
```

Open the history page. Five recordings appear, all labelled **RECORDED DEMO DATA**: DEMO-02 A and B regenerated on 2026-12-31, the same two from the 2026-12-28 archive, and the EXP-02 target of 2026-12-27. They are synthetic or throwaway Testnet data. The dashboard recomputes its figures from the stored result, so the evidence it serves is a derived document: its hash differs from the recorded original, and the Evidence tab shows both hashes and why (see "Recorded data" in the Evidence tab).

Suggested order:

1. Tick DEMO-02 A and B on the history page, press **Side by side**. Same 100 XLM volume, different structure (4 payers against 1), estimates 138,586 and 35,247 stroops. The page lists the comparability rules and says nothing is ranked by risk.
2. Open **B**. Overview: the main sentence states a hypothetical plan and selected metrics; *Estimate support* is rule-based and not a probability. *What this analysis covers* says what was and was not counted.
3. **Payments** tab: each finding opens "What this rests on" with source links only where they support the finding. *Where the money moved* has three layers (payments in, payments the target sent, assumed plan steps drawn apart).
4. **Cost** tab: change an assumption and see before/after bars; the saved analysis and its hash do not change.
5. **Evidence** tab: recorded-data panel, Testnet validation card (a dated recorded run, not a live check), and the optional Soroban explanation with a recorded Testnet run whose transactions link to public records.

## Live path (needs Testnet access)

Run the backend and dashboard as above without loading recordings, paste any Stellar address (Testnet or public Mainnet, read-only) and choose a period that has ended. The example button on the home page fills a Testnet address that had 5 payments from 3 payer addresses on 2026-12-27 (`frontend/src/example.ts`); it works only while Testnet still holds that history, which was not re-checked on 2026-12-31.

## If Testnet was reset or Horizon is down

Testnet is reset from time to time and old accounts disappear. The recordings in `demo/records/` stay valid as records of what was collected, and the offline path above does not need the network. To rebuild live data:

```bash
cd backend && source .venv/bin/activate
uvicorn app.main:app --port 8000 &
python ../demo/scripts/demo02_two_targets.py http://localhost:8000 ../demo/records/demo02_new   # needs friendbot and Horizon; takes about 2 minutes
python ../demo/scripts/load_recorded.py http://localhost:8000   # optional, loads the committed recordings next to it
```

If friendbot or Horizon refuses, the script stops with the error; nothing is faked. Keep the old records: move them to an archive folder with their date, as was done for the 2026-12-28 set (`demo/records/demo02_archive_2026-12-28/`).

The Soroban run needs the deployed contract and a funded creator key; `demo/scripts/contract04_live.py` documents the arguments. It is optional and Testnet only.

## What is recorded, and what was checked

| Item | Where | Date | Checked |
|---|---|---|---|
| DEMO-02 regenerated, 8 payment transactions and 1 setup transaction | `demo/records/demo02/` | 2026-12-31 | all 8 payment transactions read back from Horizon, successful |
| DEMO-02 first generation | `demo/records/demo02_archive_2026-12-28/` | 2026-12-28 | kept unchanged; accounts may no longer exist on Testnet |
| Soroban create, attest, claim | `demo/records/soroban_testnet.json` | 2026-12-31 | three transactions read back from Horizon, successful; the three refused calls leave no transaction |
| EXP-02 and MODEL-09 runs | `demo/experiments/`, `docs/EXPERIMENT.md` | 2026-12-27/28 | recorded runs, not live checks |

Screenshots of the current dashboard are `demo/screens/10-*.png` to `19-*.png` (2026-12-31, EXP-02 data and recordings). `01`-`03` and `demo02-two-targets.gif` predate the four-tab layout and are kept only as history.

## Narration (about 2 minutes, plain words)

> "Lumetric answers one question for an analyst: if someone wanted to reproduce this payment activity, what would one specific plan cost, under assumptions you can see and change?
>
> It reads public Stellar payments for a period. Everything it observed is kept apart from everything it assumed. The headline says it plainly: under this hypothetical plan, the selected metrics could be reproduced for about this amount. That is an estimate for one plan. It is not the lowest possible cost and it says nothing about what the people behind these addresses did.
>
> Here are two synthetic targets with exactly the same volume, one hundred XLM. One has four independent payers, the other has one payer whose fees a sponsor pays. Side by side, the observed numbers are equal, but the plan estimates differ, because a plan has to fund more accounts in the first case. Lumetric tells you whether the comparison is fair: same network, same asset, same period length. If not, it shows the values and refuses to rank them.
>
> Every finding opens a path back to its sources. Where the network records support the finding, the links are there. Where they do not, it says so. The label *Estimate support* is a rule-based summary of how complete the data and inputs are. It is not a probability and not a guarantee.
>
> You can change an assumption and see the cost move, bar by bar, without touching the saved analysis or its hash. And when you have a reward in mind, the decision card compares it with the estimate and lists what you can do next. It never decides for you.
>
> Optionally, an attestor can record the result on a Soroban contract on Testnet. The page explains who is trusted, a single attestor, and what the contract does not check. The transactions shown are a dated record, linked to the public network, not a live claim.
>
> It is decision support. A false positive is possible in both directions, so the last step is always a person."

## Not covered

Real devices, Firefox and Safari were not tested. Only classic payments are counted; path payments, account merges, claimable balances and contract transfers are not (contract transfers are shown apart and never counted). No Mainnet attestation exists or is possible from this tool.
