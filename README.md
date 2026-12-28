# Cost-to-Fake

> What would it cost, under an explicit imitation scenario, to reproduce selected metrics from activity on a Stellar address?

Cost-to-Fake is designed as a decision-support system for grant, cashback, and incentive administrators. A user chooses an existing merchant or target address and an analysis period. The system collects supported historical activity, derives observations such as volume, payment count, and distinct payers, then reports the estimated cost of a defined reproduction scenario with its assumptions and limitations.

The user evaluates the report and makes the decision. Applying a preselected payment policy through a Soroban contract is an optional integration.

**Status:** Sprint 0 (discovery/skeleton) and Sprint 1 (data and activity) are complete and verified against Stellar Testnet; Sprint 2 (scenario contract, cost components, result status, sensitivity) is implemented and unit-tested on fixtures. Sprint 3 adds the analysis API (`/analyses`, SQLite history, evidence JSON with hash, comparison, follow-up questions), verified with fixtures and live Testnet runs. Sprint 4 adds the React dashboard, checked in a browser against live Testnet data. Sprint 5 adds the optional reward-gate contract (campaign, attestation, claim, refund) and a Python client, verified with contract unit tests and a Testnet run. Sprint 6 adds sponsored-fee, new-account and third-party-target scenarios and a SAC-transfer adapter (library level). Later work (coverage report, calculation trace, scenario player, plan comparison, Testnet experiment, backend demo) is recorded per task in [docs/BACKLOG.md](docs/BACKLOG.md), which is the authority on status; discovery evidence in [docs/DISCOVERY.md](docs/DISCOVERY.md). Nothing is claimed about Mainnet or performance at scale.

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
5. Show observations, cost breakdown, assumptions, limitations, and follow-up questions.
6. The user decides. Optionally, a preselected policy can be applied through Soroban.

## Dashboard scope

- Volume, payment and unique payer counts, and daily activity.
- A flow graph that distinguishes observed transfers from assumed scenario steps.
- Available funder and fee-payer relationships, with unknowns marked.
- Scenario estimate, cost breakdown, data quality, and assumptions.
- Parameter sensitivity for the same scenario and optional grant comparison.
- Observation-based follow-up questions.
- Analysis history, compatibility-aware period comparison, and downloadable evidence JSON.

## Initial scope and limits

- The first data path covers classic Stellar payment operations to a target address, for a selected period and asset.
- General contract-address activity and x402-specific detection are not yet verified. Unsupported activity must not produce invented results.
- The first engine targets one controlled-target scenario. Sponsored-fee, new-account, and third-party-target scenarios may be added if time permits.
- A result is not evidence of fraud or a count of real people. Different funders do not prove different individuals.
- Parameters, data coverage, and model version are visible in the report. Missing or unverified information is never silently filled in.

## Planned stack

React + Vite; FastAPI + Python; Horizon and other verified Stellar data tools as necessary; SQLite and evidence JSON; optional Rust + Soroban integration. The planned demo network is Stellar Testnet.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): components, dashboard, data flow, API sketch, repository structure, and validation sequence.
- [Methodology](docs/METHODOLOGY.md): observed metrics, scenario model, cost components, limitations, and checks.
- [Discovery notes](docs/DISCOVERY.md): Testnet evidence for payment data, funders, fee payers, contract activity, and Python–Soroban.
- [Roadmap](docs/ROADMAP.md), [backlog](docs/BACKLOG.md), and [sprints](docs/SPRINTS.md): implementation planning and progress tracking.

## Setup and demo status

Implemented so far (Sprints 0–3): Horizon payment collection, activity metrics and timeline, observed relationships, the controlled-target scenario with cost components, result status and sensitivity, and an API with SQLite history, evidence JSON, comparison and follow-up questions (no product contract), plus the dashboard (landing page with address input and a labelled example result; its values live in `frontend/src/example.ts` and must be replaced after a Testnet reset), input form, flow graph, timeline, data quality, cost and sensitivity, grant comparison, questions, coverage, calculation trace, scenario player, plan comparison, history, evidence download). Endpoints: `POST /analyses`, `GET /analyses`, `GET /analyses/{id}`, `GET /analyses/{id}/evidence`, `GET /analyses/{id}/questions`, `POST /analyses/{id}/sensitivity`, `POST /analyses/compare`, `GET /health`. Optional shared bearer token: set `API_TOKEN` on the backend (and in the shell running Vite, which forwards it); without it there is no authentication, so do not expose the API publicly. Analyses interrupted by a restart are marked failed at startup. Commands below were run on macOS with Python 3.12 and Node 24.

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
demo/        discovery scripts (demo/scripts/disc0*.py); fixtures/ is empty
.env.example secret-free example configuration (Testnet URLs, empty attestor key)
```

Backend (verified: `pytest` 92 passed; `pytest` runs offline fixtures, the discovery scripts need Testnet access):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn httpx pydantic stellar-sdk pytest
python -m pytest -q
uvicorn app.main:app --reload   # serves /health, /analyses (verified); history DB path from DATABASE_URL, default ./cost_to_fake.db
```

Frontend (verified: `npm run build` and `npm test` succeed; needs Node 22.6+ for the tests and the backend running for data):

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

A spike build was deployed to Testnet during discovery (see `docs/DISCOVERY.md`); it is not the product contract. A backend demo with real Testnet input, evidence and operation links is described in [docs/DEMO.md](docs/DEMO.md) (records in `demo/records/`); a Testnet scenario experiment is in [docs/EXPERIMENT.md](docs/EXPERIMENT.md).
