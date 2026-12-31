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

Verified again on 2026-12-31 against the current four-tab report (Sprint 20). The dashboard is the React app in `frontend/`. For a short walkthrough aimed at judges see [JURY.md](JURY.md); this section is the click path with what was actually checked.

## Run

```bash
cd backend && DATABASE_URL=sqlite:///./demo.db uvicorn app.main:app --port 8000      # terminal 1
cd frontend && npm install && npm run dev                                              # terminal 2 (Vite proxies /api to :8000, or set API_URL)
```

Open `http://localhost:5173`. Live analyses need Internet access to Horizon. Without it, load the recorded analyses (`python demo/scripts/load_recorded.py`, see JURY.md); they are shown with a "recorded" banner and are never presented as live.

## Demo flow (verified 2026-12-31)

Live reads, Testnet example target `GAALBOT…54O5A`, period 2026-12-27 00:00 to 2026-12-28 00:00 UTC (5 payments), unless stated.

1. **New analysis**: address, network, asset, UTC period, optional assumptions. Nothing is prefilled except by the explicit example button. (`ui_form_check.mjs` fills and submits the form and reaches the report.)
2. **Overview tab**: the main sentence ("Under this hypothetical plan, the selected payment metrics could be reproduced for about X"), "Estimate support" (Strong/Moderate/Limited, rule-based), "What this analysis covers", the decision card ("Check a reward") and "What you can do next" (four bands plus "cannot decide", each with its own next steps).
3. **Payments tab**: findings with "What this rests on" source paths (at most 25 links per list, the real count stated), and the layered flow: payments in, observed payments the target sent, the assumed steps listed apart. With more than 10 payers only the 10 largest are drawn plus one "other addresses" row.
4. **Cost tab**: components with formulas, What-if with before/after bars, "no effect on this plan" when an input cannot matter (for example a fee change on an analysis with zero payments), the sampled cost range under Advanced, the recorded Testnet validation card.
5. **Evidence tab**: coverage, data quality, evidence JSON with its SHA-256, the Soroban explanation with the recorded Testnet run (three transaction links; all three resolved on Horizon Testnet on 2026-12-31) and the statement that the contract flow never runs on Mainnet.
6. **Side by side** (`#/side-by-side/{left}/{right}`): two targets under written comparability rules; with a partial side it warns and gives no direction; with different parameters the observed values are compared and the estimates are not.
7. **Recorded demo** (offline): the DEMO-02 records load without network; the banner says "recorded", original and derived evidence are shown apart.
8. **History**, the shareable view `#/share/{id}` and the evidence download.

## Screens

Current (2026-12-31, HACK-07): `demo/screens/10-overview.png` to `19-overview-390px.png`.

Historical, kept unchanged and NOT the current UI: `demo/screens/01-new-analysis.png`, `02-report.png`, `03-history.png` (2026-12-28, the earlier single-page report, with wording that has since changed) and `demo/screens/demo02-two-targets.gif` (the same era; made by `demo02_record.mjs` + `demo02_gif.py`, which still work on any two analyses but were not rerun). The recorded facts shown there (target, period, estimate, hashes) are unchanged. No video exists.

## What was verified (2026-12-31)

Environment: macOS, headless Chrome 159 via the DevTools protocol, Python venv, Node 24. Totals: backend `pytest` 357 passed; frontend `tsc` clean, `npm test` 20 passed, `npm run build` ok.

Six result cases were built as ordinary live analyses by `demo/scripts/ui_cases_build.py` (provenance in `demo/records/ui_cases/provenance.json`; none is synthetic, edited or recorded): complete, partial (period ends in the future), no estimate (cost inputs omitted), zero payments, one payment, many payments (111; read-only Mainnet, a busy address, last 3 hours). Extra cases for the state checks: a partial 24-hour pair, a 30-day-lock variant, and an address with no Testnet account (the analysis fails, as expected).

- `ui_cdp_check.mjs` with the six cases: all checks passed (desktop and 390 px).
- `ui_states_check.mjs` (rewritten from the old four-state script): partial coverage, zero payments, no estimate, failed, the four decision bands and their next steps, the flow's 10-payer limit and "other addresses" row, the 25-link limit, What-if no effect, side by side with a partial side and with different parameters: all passed.
- `ui_a1`..`ui_a6` on live data, `ui_a7` on recordings only, `ui_form_check.mjs`, `ui_share_check.mjs`, `ui_mainnet_check.mjs` (Mainnet read only): all passed.
- `contract03_e2e.py` re-run on Testnet (throwaway funded accounts): "E2E COMPLETE".

## Not verified

- Firefox (not installed) and Safari (installed, but no automation was set up; it needs a setting that requires an administrator), real phones and tablets; 390 px was emulated in Chrome only.
- A real network outage. Two weaker things were done: the automated `tests/test_recorded.py` (recorded analyses are served without a network call), and a run of `ui_a7_check.mjs` against a backend whose outbound connections were blocked (a dead proxy; a probe confirmed Horizon was unreachable from that process): all checks passed. That is blocked outbound access from the backend, not a disconnected machine; the Wi-Fi was not switched off.
- Mainnet beyond read-only analyses; no real funds or Mainnet transactions were made.
- Screenshot and GIF refresh (the historical ones above are not current).
