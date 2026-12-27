# Cost-to-Fake

> What would it cost, under an explicit imitation scenario, to reproduce selected metrics from activity on a Stellar address?

Cost-to-Fake is designed as a decision-support system for grant, cashback, and incentive administrators. A user chooses an existing merchant or target address and an analysis period. The system collects supported historical activity, derives observations such as volume, payment count, and distinct payers, then reports the estimated cost of a defined reproduction scenario with its assumptions and limitations.

The user evaluates the report and makes the decision. Applying a preselected payment policy through a Soroban contract is an optional integration.

**Status:** Design stage. This documentation does not claim that implementation, integrations, tests, performance, or contract deployment are complete.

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
- [Roadmap](docs/ROADMAP.md), [backlog](docs/BACKLOG.md), and [sprints](docs/SPRINTS.md): implementation planning and progress tracking.

## Setup and demo status

Only a repository skeleton exists (DISC-01). There is no analysis logic, Horizon integration, scenario engine, or contract yet. Commands below were run on macOS with Python 3.12 and Node 24.

```text
backend/     FastAPI skeleton: GET /health only
frontend/    React + Vite skeleton: static placeholder page
contracts/   reward_gate skeleton (soroban-sdk 30.1.0, spike `ping` fn only; no reward logic)
demo/        empty fixtures/ and scripts/
.env.example secret-free example configuration (Testnet URLs, empty attestor key)
```

Backend (verified: `pytest` 1 passed):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn httpx pytest
python -m pytest -q
uvicorn app.main:app --reload   # serves GET /health (verified: returned {"status":"ok"})
```

Frontend (verified: `npm run build` succeeds; `npm run dev` served HTTP 200):

```bash
cd frontend
npm install
npm run build
npm run dev
```

Contract (verified: `cargo test` 1 passed; `stellar contract build` succeeds; needs Rust with the `wasm32v1-none` target and Stellar CLI 30.x):

```bash
cd contracts/reward_gate
cargo test
stellar contract build
```

A spike build was deployed to Testnet during discovery (see `docs/DISCOVERY.md`); it is not the product contract. Demo records are not available yet.
