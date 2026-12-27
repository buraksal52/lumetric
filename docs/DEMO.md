# Cost-to-Fake — Backend demo (DEMO-BE)

Follows the backend only; no dashboard is needed. Everything here is Stellar **Testnet**; nothing is claimed about Mainnet. Recorded on 2026-12-27 UTC evening (local date 2026-12-28). A first recording used a period that had not ended yet (until 2026-12-28T00:00Z) and reported coverage `complete`; that was a flaw in the coverage rule, fixed afterwards (a period ending in the future is now `partial`), and the records were re-made with a finished period.

## 1. Setup (verified in a fresh virtual environment)

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn httpx pydantic stellar-sdk pytest
python -m pytest -q                                  # 152 passed in the fresh-venv check
DATABASE_URL=sqlite:///./demo.db uvicorn app.main:app --port 8077
```

Check: a fresh Python 3.12.10 venv was created outside the repository, exactly the `pip install` line above was run (fastapi 0.169.1, uvicorn 0.58.0, httpx 0.29.0, pydantic 2.14.4, stellar-sdk 17.1.0, pytest 9.2.0), `pytest` passed, and uvicorn served `/health`. This is the same macOS machine, not a different computer or OS; Python 3.11 was not tried.

## 2. Real Testnet input

The target is the account from the Testnet experiment (`docs/EXPERIMENT.md`, EXP-02): `GB6AX3RU5CEF5S4PTDY2HKN3QUVTMT5PEA6AKGEUGGDZ3XADIJ2RCQKL`. It received 3 payments from 2 throwaway payer accounts at about 22:46–22:47 UTC on 2026-12-27; the analyzed period is 22:00–22:50 UTC. It is a controlled example, not an organic merchant; real activity is analyzed the same way.

```bash
python demo/scripts/demo_backend.py http://127.0.0.1:8077 \
  GB6AX3RU5CEF5S4PTDY2HKN3QUVTMT5PEA6AKGEUGGDZ3XADIJ2RCQKL 2026-12-27T22:00:00Z 2026-12-27T22:50:00Z
```

The script creates the analysis, waits for the terminal status, saves the outputs to `demo/records/` and recomputes the evidence hash on its own.

## 3. Recorded result (`demo/records/`)

| Item | Result |
|---|---|
| Status | complete; coverage complete (stop reason: reached period start; the period had ended at collection time) |
| Observed | 3 payments, 2 payers, 100,000,000 stroops (10 XLM) |
| Observed fees (fee lookups, 3 transactions) | 300 stroops, all lookups succeeded |
| Observed funder of the payers | `GAIH3ULL…NSR` for both (first operation `create_account`; not an identity claim) |
| Ledger range of counted transactions | 6477592–6477596 |
| Scenario (controlled_target v0.1.0, lock 1 day, rate 0.05, fee 100) | estimate 10,132 stroops (1,000 fees + 9,132 opportunity cost); 10 operations |
| Evidence hash | `5d46934a628ee2c4…` (full value in `evidence.json`); independently recomputed: MATCH |
| Operation links | `https://horizon-testnet.stellar.org/operations/27821045796843521`, `…27821054386769921`, `…27821062976724993`; each opened and showed a successful 3.3333334 / 3.3333333 / 3.3333333 XLM payment to the target |

Files: `analysis.json` (stored record with status history), `evidence.json` (canonical evidence with coverage report, calculation trace, scenario player), `plan.json` (`GET /analyses/{id}/plan`), `questions.json`.

The observation (3 payments, 2 payers, 10 XLM) equals the one the Testnet experiment was planned with, and the estimate equals the engine's pre-run expectation. This agreement is expected because the target was created for that experiment; it is not independent validation of the model.

## 4. What to read, in order

1. `analysis.json` → `result.observations` (observed) and `result.scenario` (assumed plan and estimate). They are kept separate; the scenario carries its assumptions and `feasibility_validated: false`.
2. `evidence.json` → `coverage_report` (what was reached), `calculation_trace` (how the total is built, observed vs estimated fees), `scenario_player` (hypothetical steps), `limitations`, `integrity`.
3. Open the operation links in a browser to check the observed payments against Horizon.

## 5. Soroban flow (optional, separate)

Not part of the analysis above. The reward-gate contract (campaign with deposit, attestation, claim, refund) and its Python client were built and run on Testnet in CONTRACT-01..03; transaction ids and results are in `docs/BACKLOG.md`. The contract does not verify history or the cost estimate and trusts one attestor. CONTRACT-03 used a directly supplied cost. CONTRACT-04 later added `POST /campaigns/{id}/attest` and was run live with this same analysis: campaign created, attestation submitted through the endpoint (cost 10,132 stroops), claim paid (see the CONTRACT-04 record in `docs/BACKLOG.md`; script `demo/scripts/contract04_live.py`). Reproduce with `contracts/reward_gate` (`cargo test`, `stellar contract build`) and `demo/scripts/contract03_e2e.py`; these steps were not re-run for this demo document.

## 6. Limitations and unsupported capabilities

- Only classic `payment` operations to the target are counted; path payments, contract activity (including SAC transfers, which exist only as an unwired adapter), x402 and anything else are not counted.
- The estimate is for one defined plan under stated assumptions; it is not a proven minimum, not evidence about the target, and not a safety guarantee. One separate Testnet example was executed (fees matched), which does not validate this analysis' plan.
- A shared funder or fee payer does not show common control.
- Not verified: Mainnet, issued-asset analyses end to end, large addresses and rate limits, muxed accounts, fee refunds, a different OS or Python 3.11, the dashboard (not part of this branch).
- No authentication; do not expose the API publicly. Analyses run in one process and are not recovered after a crash.
- Testnet can be reset; links and the target may stop resolving then. The saved records stay as a snapshot.
