<p align="center"><img src="frontend/public/favicon.svg" width="80" alt="Lumetric disc mark"></p>

<h1 align="center">Lumetric</h1>

<p align="center"><b>What would it cost, under an explicit imitation scenario, to reproduce selected metrics from activity on a Stellar address?</b><br>Decision support for grant, cashback and incentive administrators. No fraud verdicts. No made-up minimums. Every number shows the assumptions behind it.</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue.svg" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/react-18-61dafb.svg" alt="React 18">
  <img src="https://img.shields.io/badge/typescript-5-3178c6.svg" alt="TypeScript 5">
  <img src="https://img.shields.io/badge/soroban--sdk-30.1.0-7d00ff.svg" alt="soroban-sdk 30.1.0">
  <img src="https://img.shields.io/badge/network-Stellar%20Testnet-black.svg" alt="Stellar Testnet">
</p>

![Two targets with the same volume and different structure, side by side](demo/screens/demo02-two-targets.gif)

## The problem

High transaction counts or volume do not, by themselves, prove demand from many real users. Under particular conditions, accounts under common control and recycled funds can produce very similar metrics. An evaluator handing out a grant or cashback has no quick way to ask: *how cheap would it be to fake this?*

Lumetric does not label a project fraudulent. It shows the evaluator what a **defined scenario** may cost and exactly which assumptions drive the estimate.

| Illustrative example only | Value |
| --- | ---: |
| Observed volume | USD 10,000 equivalent |
| Estimated scenario cost | USD 14 equivalent |
| Grant under consideration | USD 500 |

An evaluator might ask for further evidence instead of relying on volume alone. The example does not prove the merchant ran the scenario, or that USD 14 is the global minimum.

## What Lumetric does

Pick a Stellar address, a network, an asset and a period that has ended. Lumetric then:

1. **Collects** the supported Horizon payment activity and records every data gap.
2. **Derives** observed metrics: volume, payment count, distinct payers, a daily timeline, funder and fee-payer relationships (unknowns marked).
3. **Models** one stated, hypothetical reproduction plan from those summary metrics and explicit parameters.
4. **Reports** a decision card (reward against the estimate), neutral key findings, a rule-based estimate-support label, cost breakdown, assumptions, limitations and follow-up questions.
5. **Leaves the decision to you.** Applying a preselected payment policy through a Soroban contract is optional.

```mermaid
flowchart LR
  A[Stellar address<br>+ period + asset] --> B[Horizon collector<br>pagination · filters · gaps]
  B --> C[Observed metrics<br>+ relationships]
  C --> D[Scenario engines<br>+ cost components]
  D --> E[Report<br>decision card · evidence JSON + hash]
  E -. optional .-> F[Soroban reward_gate<br>Testnet only]
```

![Result overview](demo/screens/10-overview.png)

## Highlights

- **Decision card.** Compare an entered reward with the estimate under an editable example policy, with a "what you can do next" panel for each outcome.
- **Estimate support, not confidence theatre.** A rule-based Strong / Moderate / Limited label, explicitly not a probability or a guarantee.
- **Layered flow graph.** Observed payments in, observed payments the target sent, and the assumed plan steps drawn apart. Each is marked observed or assumed.
- **Source path.** Every finding, signal and evidence item links to the records it rests on, with the real count stated.
- **Assumption lab.** Change a parameter and see before/after cost bars. The saved analysis and its hash do not change.
- **Sensitivity and ranges.** Parameter sensitivity, low/base/high example attacker profiles, and a seeded sampled cost range with editable bounds.
- **Side by side.** Two targets compared under written comparability rules (`#/side-by-side/{left}/{right}`). Nothing is ranked by risk.
- **Four scenario engines.** Controlled target, sponsored fee, new account and third-party target, compared through the plan-comparison endpoint. None is a proven minimum.
- **Evidence you can hash.** Downloadable evidence JSON with a hash, analysis history and compatibility-aware period comparison.
- **Read-only share view.** A printable report at `#/share/{id}`.
- **Plain-language glossary.** A "?" next to every metric explains it.
- **Offline demo.** Recorded analyses load without network access and are labelled as recorded, with original and derived evidence kept apart.

| Layered flow | Assumption lab | Side by side |
|---|---|---|
| ![Layered flow](demo/screens/13-layered-flow.png) | ![Assumption lab](demo/screens/14-assumption-lab.png) | ![Side by side](demo/screens/17-side-by-side.png) |

## Honest by design

- **Observed data and scenario assumptions are kept apart**, in the UI, in the API and in the evidence file.
- **An estimate is not a proven minimum**, a fraud verdict or a count of real people. Different funders do not prove different individuals.
- **Missing or unverified information is never silently filled in.** Unsupported activity (general contract-address activity, x402-specific detection) produces no invented results.
- **Recorded and live data are never presented alike.** Recorded demo data is labelled on screen.
- **Parameters, data coverage and model version are visible** in every report.

## Verified scope

| Area | Status |
|---|---|
| Testnet live runs, scenario experiment (two executed plans), contract flow | Verified. See [docs/DISCOVERY.md](docs/DISCOVERY.md), [docs/EXPERIMENT.md](docs/EXPERIMENT.md) and [docs/DEMO.md](docs/DEMO.md). |
| Mainnet analysis | Read-only, run on a small set of addresses only (`demo/records/data06_mainnet.json`). No claim about fee surges or large-scale use. |
| Contract and attestation flow | Testnet only. |
| First data path | Classic Stellar payment operations to a target address, plus payments the target sent. Other ways money can leave are not counted. |

All planned work through Sprint 20 (hackathon preparation, HACK-01 to HACK-07) is recorded as done in [docs/BACKLOG.md](docs/BACKLOG.md), which is the authority on status.

## Quick start

Requirements: Python 3.11+ (tested on 3.12) and Node 22.6+ (tested on 24).

### Fastest path: offline, with recorded data (about 3 minutes)

```bash
# terminal 1: backend with a fresh database
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn httpx pydantic stellar-sdk pytest
DATABASE_URL=sqlite:///./jury.db uvicorn app.main:app --port 8000

# terminal 2: load the recordings (standard library only)
python3 demo/scripts/load_recorded.py http://localhost:8000

# terminal 3: dashboard
cd frontend && npm install && npm run dev      # http://localhost:5173/#/history
```

Five recordings appear, all labelled **RECORDED DEMO DATA**. Tick DEMO-02 A and B and press **Side by side**: the same 100 XLM volume, four payers against one, very different estimates. The full walkthrough is in [docs/JURY.md](docs/JURY.md).

### Live path (needs Testnet access)

Run the backend and dashboard as above without loading recordings, then paste any Stellar address (Testnet, or public Mainnet read-only) and choose a period that has ended. Copy `.env.example` to `.env` for the Testnet URLs.

### Tests

```bash
cd backend && python -m pytest -q          # offline fixtures
cd frontend && npm test && npm run build   # needs Node 22.6+
cd contracts/reward_gate && cargo test && stellar contract build
```

The contract needs Rust with the `wasm32v1-none` target and Stellar CLI 30.x. Test counts change with the code, so run them yourself rather than trusting a number in a README.

## Tech stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI, Pydantic, httpx, stellar-sdk, SQLite |
| Frontend | React 18, TypeScript, Vite |
| Data source | Stellar Horizon |
| Contract | Rust, Soroban (`reward_gate`, soroban-sdk 30.1.0), optional |

## Repository structure

```text
backend/     FastAPI app and tested library code
  app/stellar/    minimal Horizon client
  app/core/       collector, activity metrics, relationships, scenarios,
                  costs, sensitivity, evidence + hash, comparison, questions
  app/api/        endpoints        app/services/  analysis pipeline
  app/storage/    in-memory and SQLite repositories
frontend/    React + Vite dashboard (Vite /api proxy; API_URL overrides http://127.0.0.1:8000)
contracts/   reward_gate: campaign + deposit, attest, claim, refund; trusts one attestor
demo/        discovery, experiment and demo scripts, recorded outputs, screenshots
docs/        architecture, methodology, discovery, jury path, roadmap, backlog, sprints
```

## API

Main endpoints: `POST /analyses`, `GET /analyses`, `GET /analyses/{id}`, and per analysis `/evidence`, `/questions`, `/flow`, `/plan`, `/findings`, `/signals`, `/confidence`, `/profiles`, `/validation`, `POST /sensitivity`, `/plan-comparison`, `/decision`. Also `POST /analyses/compare`, `POST /analyses/batch-comparison`, `GET /glossary`, `GET /health` and the optional `POST /campaigns/{id}/attest`. The sketch is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Set `API_TOKEN` on the backend (and in the shell running Vite, which forwards it) for an optional shared bearer token. Without it there is no authentication, and there is no rate limiting either, so **do not expose the API publicly**. Analyses interrupted by a restart are marked failed at startup.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): components, dashboard, data flow, API sketch, validation sequence.
- [Methodology](docs/METHODOLOGY.md): observed metrics, scenario model, cost components, limitations, checks.
- [Discovery notes](docs/DISCOVERY.md): Testnet evidence for payments, funders, fee payers, contract activity, Python–Soroban.
- [Path for judges](docs/JURY.md): offline run, live path, rebuild after a Testnet reset, narration.
- [Demo](docs/DEMO.md), [experiment](docs/EXPERIMENT.md), [roadmap](docs/ROADMAP.md), [backlog](docs/BACKLOG.md) and [sprints](docs/SPRINTS.md).

## Limitations

- A result is not evidence of fraud, and an address is not a person.
- Only classic payment operations are analysed. Contract (SAC) transfers are shown apart from payments.
- No proven minimum cost, and no contract or attestation flow on Mainnet.
- No rate limiting or user accounts in the API.
- The read-only share view (`#/share/{id}`) has no access control: anyone who can reach the server and knows the id can open it.
- The landing-page example values live in `frontend/src/example.ts` and must be replaced after a Testnet reset.

## Team

Ömer Burak ŞAL: [buraksal52](https://github.com/buraksal52)

Hale Sezin ÖZORMAN: [seziyy](https://github.com/seziyy)

## License

No license file has been added to this repository yet.
