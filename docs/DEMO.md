# Lumetric — Backend demo (DEMO-BE)

Follows the backend only; no dashboard is needed. Everything here is Stellar **Testnet**; nothing is claimed about Mainnet. Recorded on 2026-12-27 UTC evening (local date 2026-12-28). A first recording used a period that had not ended yet (until 2026-12-28T00:00Z) and reported coverage `complete`; that was a flaw in the coverage rule, fixed afterwards (a period ending in the future is now `partial`), and the records were re-made with a finished period.

## 1. Setup (verified in a fresh virtual environment)

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn httpx pydantic stellar-sdk pytest
python -m pytest -q                                  # 152 passed in the fresh-venv check of 2026-12-28; the suite has grown since (327 passed on 2026-12-31, current checkout)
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
- Authentication is an optional single shared token (`API_TOKEN`); do not expose the API publicly. Analyses run in one process; after a crash they are marked failed at the next start, not resumed.
- Testnet can be reset; links and the target may stop resolving then. The saved records stay as a snapshot.

---

# Dashboard demo (DEMO-UI)

> **Outdated in part (noted 2026-12-31).** This section, its flow below and `demo/screens/01-03-*.png` were recorded on 2026-12-28 against the earlier single-page report. The result page is now four tabs (UI-07, UI-08) with new wording (the main sentence and "Estimate support"). The screenshots, the GIF `demo02-two-targets.gif` and the scripts `ui_states_check.mjs`, `ui_mainnet_check.mjs` and `demo02_record.mjs` were not redone in HACK-07; current screenshots are `demo/screens/10-*` to `19-*` and the walkthrough is `docs/JURY.md`. The recorded facts (target, period, estimate, hashes, operation links) are unchanged.

The dashboard is the React app in `frontend/` (UI-01..05 from the dashboard track, plus the coverage, trace, plan-step and plan-comparison panels added in COV-UI, TRACE-UI, PLAY-UI and PLANCMP-UI, deliberately plain styling). Recorded 2026-12-27 UTC evening against the real API and real Testnet data (the same controlled target as above, period 2026-12-27T22:00Z–22:50Z).

## Run

```bash
cd backend && DATABASE_URL=sqlite:///./demo.db uvicorn app.main:app --port 8000      # terminal 1
cd frontend && npm install && npm run dev                                              # terminal 2 (Vite proxies /api to :8000)
```

Open `http://localhost:5173`, enter the target and period (or create the analysis through the API and open `#/analysis/<id>`), then follow the flow below.

## Demo flow (script for a live demo or a video)

1. **New analysis** (`01-new-analysis.png`): address, network, asset, UTC period, optional assumptions. Nothing is prefilled except through the explicit example button.
2. **Report header**: status, volume 10 XLM, 3 payments, 2 payer addresses, estimate 0.0010132 XLM with the label that it is not a minimum (`02-report.png`).
3. **Where the money moved**: observed payer→target edges with operation links, assumed plan steps drawn differently and toggleable.
4. **Data quality** and **What the collection reached**: measured / assumed / missing, requested period, ledger range 6477592–6477596, "period ended when collected: yes".
5. **Cost** and **How the total is built**: components with formulas, zero assumptions listed, observed fees (300 stroops, 3 of 3 transactions) apart from the estimated plan fees (1,000 stroops, 10 operations).
6. **The plan, step by step**: Previous/Next through the 4 hypothetical steps, cumulative operations and fees.
7. **Other plans on the same activity**: sponsor access "yes", base reserve 5,000,000, lock days 1 → table; the sponsored row is not ranked; "lowest among the compared plans only".
8. **History** (`03-history.png`) and the evidence download.

Screens: `demo/screens/01-new-analysis.png`, `02-report.png`, `03-history.png`. No video was produced; the script above is the video outline.

## What was verified

- `npm test` 5 passed, `npm run build` (tsc + vite) succeeded (record of 2026-12-28; the dashboard was restructured afterwards, see the note at the top of this section).
- `demo/scripts/ui_cdp_check.mjs` drove headless Chrome (DevTools Protocol, Chrome on this Mac) against the running backend and Vite dev server: 14 checks passed (report loaded with data; coverage, trace and player panels show the expected values; Previous disabled on step 1; three Next clicks reach step 4 of 4 with "Operations so far: 10 of 10" and Next disabled; plan-comparison form filled through the page and submitted; table shows controlled_target, new_account, third_party_target; sponsored row listed as not compared; lowest-among-compared wording present).
- `demo/scripts/ui_render_check.tsx` rendered the panels' view components with real API data (7 checks).
- Screenshots were opened and inspected.

## Not verified

- Typing the analysis into the first form and submitting it (the analysis was created through the API with the same body); Firefox/Safari; phone widths for the new panels; the Claude-in-Chrome extension (it was not connected, so a plain headless Chrome was used).
- The new panels' styling is minimal and not final.
- This demo is a controlled Testnet example, not organic activity; no Mainnet.
