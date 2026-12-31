# Lumetric

> What would it cost, under an explicit imitation scenario, to reproduce selected metrics from activity on a Stellar address?

Lumetric is designed as a decision-support system for grant, cashback, and incentive administrators. A user chooses an existing merchant or target address and an analysis period. The system collects supported historical activity, derives observations such as volume, payment count, and distinct payers, then reports the estimated cost of a defined reproduction scenario with its assumptions and limitations.

The user evaluates the report and makes the decision. Applying a preselected payment policy through a Soroban contract is an optional integration.

**Status:** All planned work through Sprint 20 (hackathon preparation, HACK-01..07) is recorded as done in [docs/BACKLOG.md](docs/BACKLOG.md), which is the authority on status; nothing planned remains open (see [Intentionally not done](#intentionally-not-done)). Verified on Stellar Testnet with live runs, a Testnet scenario experiment (two executed plans), and a Testnet contract flow. Public-network (Mainnet) analysis is read-only and was run on a small set of addresses only (`demo/records/data06_mainnet.json`); the contract and attestation flow is Testnet-only, and nothing is claimed about Mainnet performance, fee surges or large-scale use. Discovery evidence is in [docs/DISCOVERY.md](docs/DISCOVERY.md).

## Why?

High transaction counts or volume do not by themselves prove demand from a large number of real users. Under particular conditions, accounts under common control and recycled funds may produce similar metrics. The goal is not to label a project fraudulent; it is to show the evaluator what a defined scenario may cost and exactly which assumptions drive the estimate.

Illustrative example only:

| Indicator | Value |
| --- | ---: |
| Observed volume | USD 10,000 equivalent |
| Estimated scenario cost | USD 14 equivalent |
| Grant under consideration | USD 500 |

An evaluator might ask for further evidence rather than relying only on the volume. This example does not prove the merchant performed the scenario or that USD 14 is the global minimum.

## Workflow

1. Select the address, network, period, and asset.
2. Collect supported Stellar activity and record data gaps.
3. Derive observed metrics, a timeline, and available relationships.
4. Calculate a defined imitation scenario from the observed summary metrics and explicit parameters.
5. Show a decision card (reward against the estimate), neutral key findings, an estimate-support label (rule-based; not a probability or a guarantee), observations, cost breakdown, assumptions, limitations, and follow-up questions.
6. The user decides. Optionally, a preselected policy can be applied through Soroban.

## Dashboard scope

- Volume, payment and unique payer counts, and daily activity.
- A layered flow graph: observed payments in, observed payments the target sent (each marked as observed, not as part of the plan), and the assumed plan steps listed apart; at most 10 payer rows plus one "other addresses" row.
- A coverage summary and a source path: each finding, signal and evidence item links to the records it rests on (at most 25 links per list, with the real count stated).
- Available funder and fee-payer relationships, with unknowns marked.
- Scenario estimate, cost breakdown, data quality, and assumptions.
- A decision card that compares an entered reward with the estimate under an editable example policy, a "what you can do next" panel for each outcome, key findings, and a rule-based estimate-support label (Strong / Moderate / Limited); a "?" glossary explains every metric.
- Parameter sensitivity, low/base/high example attacker profiles, a seeded sampled cost range with editable bounds (under Advanced), before/after cost bars in What-if, contract (SAC) transfers shown apart from payments, a ranking of several analyses by reward against estimate, where the base fee and reserve came from (fetched from Horizon or entered), and the Testnet validation record.
- A side-by-side view of two targets under written comparability rules (`#/side-by-side/{left}/{right}`), separate from the period comparison.
- A Soroban explanation with a recorded Testnet run (full transaction hashes; Testnet only), and loading of recorded demo analyses without network access, labelled as recorded with the original and derived evidence kept apart.
- A read-only, printable report view (`#/share/{id}`).
- Observation-based follow-up questions.
- Analysis history, compatibility-aware period comparison, and downloadable evidence JSON.

## Initial scope and limits

- The first data path covers classic Stellar payment operations to a target address, for a selected period and asset.
- General contract-address activity and x402-specific detection are not yet verified. Unsupported activity must not produce invented results.
- Four scenario engines exist (controlled target, sponsored fee, new account, third-party target). An analysis runs the controlled-target scenario; the others are compared through the plan-comparison endpoint, and none of them is a proven minimum.
- A result is not evidence of fraud or a count of real people. Different funders do not prove different individuals.
- Parameters, data coverage, and model version are visible in the report. Missing or unverified information is never silently filled in.

## Planned stack

React + Vite; FastAPI + Python; Horizon and other verified Stellar data tools as necessary; SQLite and evidence JSON; optional Rust + Soroban integration. The planned demo network is Stellar Testnet.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): components, dashboard, data flow, API sketch, repository structure, and validation sequence.
- [Methodology](docs/METHODOLOGY.md): observed metrics, scenario model, cost components, limitations, and checks.
- [Discovery notes](docs/DISCOVERY.md): Testnet evidence for payment data, funders, fee payers, contract activity, and Python–Soroban.
- [Path for judges](docs/JURY.md): offline run with recorded data, live path, rebuild after a Testnet reset, narration.
- [Roadmap](docs/ROADMAP.md), [backlog](docs/BACKLOG.md), and [sprints](docs/SPRINTS.md): implementation planning and progress tracking.

## Setup and demo status

Implemented (see the backlog for each item's evidence): Horizon payment collection (incoming, and payments sent by the target, with the returned share; classic payments only, other ways money can leave are not counted), activity metrics and timeline, observed relationships, scenario engines with cost components (including an account-acquisition parameter), result status, sensitivity and example profiles, and an API with SQLite history, evidence JSON with hash, comparison, follow-up questions, glossary, decision card, findings, confidence, plan comparison, flow and Testnet validation, plus the dashboard (landing page with a labelled example result whose values live in `frontend/src/example.ts` and must be replaced after a Testnet reset; input form, a result page with Overview, Payments, Cost and Evidence tabs, history, evidence download, shareable view). Endpoints: `POST /analyses`, `GET /analyses`, `GET /analyses/{id}`, `GET /analyses/{id}/evidence`, `/questions`, `/flow`, `/plan`, `/findings`, `/signals`, `/confidence`, `/profiles`, `/validation`, `POST /analyses/{id}/sensitivity`, `/plan-comparison`, `/decision`, `POST /analyses/compare`, `POST /analyses/batch-comparison`, `GET /glossary`, `GET /health`, and the optional `POST /campaigns/{id}/attest`. Optional shared bearer token: set `API_TOKEN` on the backend (and in the shell running Vite, which forwards it); without it there is no authentication and there is no rate limiting, so do not expose the API publicly. Analyses interrupted by a restart are marked failed at startup. Commands below were run on macOS with Python 3.12 and Node 24.

```text
backend/     FastAPI app and tested library code:
             app/schemas/analysis.py     normalized models (period, asset, payment, data quality)
             app/stellar/horizon_client.py  minimal Horizon client
             app/core/collector.py       target payment collection (pagination, filters, partial status)
             app/core/activity.py        volume, count, distinct payers, daily timeline
             app/core/relationships.py   observed edges, funders, fee payers
             app/core/scenarios/         controlled-target plan and scenario result
             app/core/costs.py, sensitivity.py  cost components, parameter sensitivity
             app/core/evidence.py, comparison.py, questions.py  evidence JSON + hash, comparison, follow-up questions
             app/api/, services/, storage/  endpoints, analysis pipeline, in-memory and SQLite repositories
frontend/    React + Vite dashboard (calls the API through the Vite /api proxy; API_URL overrides http://127.0.0.1:8000)
contracts/   reward_gate contract (soroban-sdk 30.1.0): campaign + deposit, attest, claim, refund; trusts one attestor
demo/        discovery, experiment and demo scripts (demo/scripts/), recorded outputs (demo/records/, demo/experiments/), screens
.env.example secret-free example configuration (Testnet URLs, empty attestor key)
```

Backend (`pytest` runs offline fixtures; the discovery scripts need Testnet access. Last run 2026-12-31 on this checkout: 357 passed. Counts change with the code; run it yourself):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn httpx pydantic stellar-sdk pytest
python -m pytest -q
uvicorn app.main:app --reload   # serves /health, /analyses (verified); history DB path from DATABASE_URL, default ./lumetric.db
```

Frontend (last run 2026-12-31: `tsc`, `npm run build` ok and `npm test` 20 passed; needs Node 22.6+ for the tests and the backend running for data):

```bash
cd frontend
npm install
npm test
npm run build
npm run dev    # http://localhost:5173
```

Contract (verified: `cargo test` 1 passed; `stellar contract build` succeeds; needs Rust with the `wasm32v1-none` target and Stellar CLI 30.x):

```bash
cd contracts/reward_gate
cargo test
stellar contract build
```

A spike build was deployed to Testnet during discovery (see `docs/DISCOVERY.md`); it is not the product contract. A backend demo with real Testnet input, evidence and operation links is described in [docs/DEMO.md](docs/DEMO.md) (records in `demo/records/`); a Testnet scenario experiment is in [docs/EXPERIMENT.md](docs/EXPERIMENT.md). A two-target demo with the same volume and different structure is in [demo/records/demo02/README.md](demo/records/demo02/README.md); its data is synthetic and labelled as such on screen.

## Intentionally not done

Nothing planned is deferred any more: Monte Carlo ranges (MODEL-10) are built. Stated by design: no fraud verdict, no proven minimum cost, no count of real people, no contract or attestation flow on Mainnet, no rate limiting or user accounts in the API, and no access control on the read-only shareable view (`#/share/{id}`): anyone who can reach the server and knows the id can open it.
