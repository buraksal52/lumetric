# Lumetric — Technical Architecture

Status: Design document, kept in step with the code (repository layout regenerated 2026-12-31). Sprints 0–1 verified parts of it on Stellar Testnet (see `DISCOVERY.md` and `BACKLOG.md`): payment collection, activity metrics, funder/fee-payer lookup, Python–Soroban call path. Sprint 2 added the scenario engine as library code. Sprint 3 added the API (create/status/list, SQLite history, evidence with canonical hash, comparison, questions), tested with fixtures and live Testnet runs. Sprint 4 added the sensitivity endpoint and the dashboard. The reward-gate contract (campaign, attest, claim, refund) and a Python client exist (Testnet only). Per-task status, including endpoints added later, is in `BACKLOG.md`.

## 1. Purpose and scope

The user selects an existing Stellar merchant/target address and period. The system analyzes the supported historical activity, estimates the cost of a defined scenario that reproduces selected summary metrics, and presents findings with follow-up questions. The user makes the decision. Applying a preselected payment policy through Soroban is optional.

The output is not proof of fraud, a real user count, a safety guarantee, or a proven minimum over all possible attacks. The first engine evaluates one defined plan. The plan's feasibility and each parameter's source are reported separately.

The first data adapter covers classic Stellar payments to a specific address, during a selected period, in one specified asset. General contract-address activity and x402-specific detection are not verified; unsupported activity must not produce invented results. x402-specific recognition is outside the first version.

## 2. System flow

1. The user supplies an address, network, UTC period, asset, scenario parameters, and an optional reward amount.
2. The API creates an analysis record; the data adapter collects paginated records and available relationships.
3. Normalization records coverage, sources, ledger range, and missing fields, and deduplicates operations.
4. The activity engine derives observed volume, payment count, distinct payers, time series, and known relationships.
5. The scenario engine uses the observation summary and assumptions to produce a plan and cost breakdown.
6. The question engine recommends follow-up questions based on observations. The report service adds evidence and data quality.
7. The dashboard separates observations, assumptions, and derived results. The user decides; an optional authorized contract flow can be invoked separately.

## 3. Technology decisions

- React + Vite dashboard; FastAPI + Python backend, one application with modular code.
- Horizon and other verified Stellar tools where necessary; external source coverage must be tested.
- SQLite for development and a single-instance demo; JSON evidence and a file hash. Concurrency, backup, and access require further design for production.
- Rust + Soroban for optional incentive integration; one authorized attestor is a trust assumption.
- Monetary calculations use integer smallest units or Decimal; unit, precision, and rounding are explicit and versioned.

## 4. Data boundaries

The period is UTC `[start, end)`. An issued asset is identified by code plus issuer; native assets have a separate type. Count only successful, supported operations matching target and selected asset. Deduplicate operation IDs and do not count a transaction fee once per operation. Record pagination, timeouts, source limits, and partial responses.

Only report observed fees, fee payers, first known funders, and transfers when accessible and verified; otherwise record unknown. The way fee-bump sources and relationships are resolved must be validated. A shared funder does not prove one person, separate funders do not prove different people, and a different fee payer is not automatically fraudulent.

The flow graph shows observed, source-referenced edges within collected coverage and separately labeled assumed scenario steps. An unobserved return is not a historical event. Apply graph limits and aggregation, and disclose truncation. Complete history and processing time for millions of operations are not guaranteed; volume limits and scaling remain to be investigated.

## 5. Scenario and calculation

First plan: assume the actor controls payer accounts and the target or the return of funds. Explicitly list funding, payment, return, and necessary setup steps. Determine transaction counts, fees, capital, and duration using parameters and verified protocol constraints. Matching aggregate metrics is not identical to replaying historical activity.

Estimated total = non-recoverable transaction/setup fees + other non-recoverable costs + assumed opportunity cost of locked capital + justified external-service/account-acquisition cost. Do not double-count. Recoverable principal is not an outright expense. If acquisition cost is unknown, a zero assumption is disclosed and does not prove actual zero cost. In the simple model, opportunity cost is locked amount × annual rate × days / 365; record rate, period, and rounding.

If fees and reward use different assets, record conversion rate, source or manual origin, and timestamp. Do not portray a user-entered rate as a verified market price. Mark unverified or incomplete scenarios accordingly. A working Testnet example does not prove the minimum across all attacks.

Scenario interface: normalized observation summary + versioned assumption set → plan steps, cost components, total, unit, warnings, and validation status. The initial implementation is the controlled-target scenario; sponsored-fee, new-account, and third-party-target scenarios come later. Sensitivity varies parameters within the same scenario and discloses changed inputs.

## 6. Dashboard requirements

- Overview: address, period, asset, volume, payments, distinct payers, and scenario result.
- Flow graph: separate observed edges and assumed steps; include transaction references and coverage/truncation.
- Funder and fee-payer relationships: known and unknown states, without identity or fraud claims.
- Timeline: daily volume, payments, and daily distinct payers; daily distinct counts cannot simply be summed into a period-wide distinct count.
- Assumptions and data-quality panel: measured, assumed, missing, and unsupported fields.
- Parameter sensitivity within the same scenario version.
- Grant/incentive comparison: estimate / positive reward amount; not a fraud probability or certain profit. Conversion is transparent.
- Evidence recommendations: predefined follow-up questions based on observations; no automatic accusation.
- Analysis history: compare periods for the same address while showing metric, asset, coverage, model version, parameter, and exchange-rate differences; warn when incompatible.
- Evidence JSON and transaction links; make limitations and policy status visible.

## 7. API sketch

- `POST /analyses`: create a job with address, network, period, asset, and scenario parameters; return analysis ID/status.
- `GET /analyses/{id}`: observations, result, quality, and status.
- `GET /analyses/{id}/flow`: source-referenced observed edges and assumed steps.
- `POST /analyses/{id}/sensitivity`: recalculate with a new parameter set without mutating the original.
- `GET /analyses/{id}/evidence`: versioned evidence JSON.
- `POST /analyses/compare`: compare two records and compatibility differences.
- `GET /analyses/{id}/questions`, `/plan`, `/findings`, `/signals`, `/confidence`, `/profiles`, `/validation`, `/monte-carlo` (POST, seeded cost range) and `/monte-carlo/defaults`: follow-up questions, the scenario plan, key findings, descriptive structural signals (supporting information, no verdict), confidence label, example profiles and the Testnet validation record.
- `POST /analyses/batch-comparison`: rank 2–20 stored analyses with a decision card by reward-to-estimate, only within comparable groups (read-only).
- `POST /analyses/{id}/plan-comparison` and `POST /analyses/{id}/decision`: compare plans; compare an entered reward with the estimate (stored in the result and the evidence).
- `GET /glossary`: plain-language definitions (group, short, why) with technical details; the dashboard shows them in "?" panels and on `#/glossary`. `GET /health`.
- `POST /campaigns/{id}/attest`: authorized integration only; submit an eligible result matching policy; Testnet-only, public-network analyses are refused.

Statuses: `queued`, `collecting`, `analyzing`, `complete`, `partial`, `failed`. Missing critical data or a failed query must not be presented as complete. Even if a synchronous demo is possible, large queries need bounded work and explicit status; SQLite is a single-worker demo assumption. Handle repeated requests without duplicate records/payments.

## 8. Evidence format

Versioned evidence JSON includes network, address, `[start,end)`, asset, data source, collection time/ledger range, pagination and coverage, operation/transaction IDs, known/unknown fields, measurements, engine version, scenario plan, parameters, conversion source/rate, intermediate calculations, results, and warnings. A defined canonical serialization produces a hash. Without access to raw data or a reproducible snapshot, a hash alone does not permit replay. A hash supports file integrity; it does not prove truth or completeness.

## 9. Optional Soroban integration

A user may use the report without a contract. A campaign fixes target, beneficiary, reward asset/amount, measurement period, claim deadline, authorized attestor, and versioned policy. Attestation binds campaign ID, target, period, scenario/model version, policy hash, cost, unit, evidence hash, and expiration. The contract checks authorization, matching fields, duration, unit, campaign status, and one-payment rules; claim pays the designated beneficiary and eligible refunds are returned after the deadline.

An optional example policy rejects a claim when reward exceeds the selected scenario estimate and permits it when all other conditions pass. This is not a safety proof. The contract does not independently verify history or calculation and trusts one authorized service. Protect the attestor key and service access.

## 10. Suggested repository structure

```text
lumetric/
├── README.md, AGENTS.md, CLAUDE.md, .env.example, .gitignore
├── docs/                 ARCHITECTURE, METHODOLOGY, ROADMAP, SPRINTS, BACKLOG, DISCOVERY, EXPERIMENT, DEMO, DESIGN_OUTGOING_PAYMENTS
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py
│   │   ├── api/   analyses.py, campaigns.py
│   │   ├── schemas/   analysis.py, api.py
│   │   ├── stellar/   contract_client.py, horizon_client.py, network_params.py, sac_transfers.py
│   │   ├── core/   activity.py, batch_comparison.py, collector.py, comparison.py, confidence.py, contract_transfers.py, costs.py, coverage.py, decision.py, evidence.py, findings.py, flow.py, glossary.py, montecarlo.py, normalization.py, outgoing.py, plan_comparison.py, player.py, profiles.py, questions.py, recorded.py, refs.py, relationships.py, sensitivity.py, side_by_side.py, signals.py, testnet_validation.json, trace.py, validation.py
│   │   ├── core/scenarios/   controlled_target.py, new_account.py, result.py, sponsored_fee.py, third_party_target.py
│   │   ├── services/   analysis_service.py, plan_comparison_service.py
│   │   ├── storage/   repository.py, sqlite_repository.py
│   └── tests/   one test_*.py module per area, fixtures/ (real Testnet records)
├── frontend/
│   ├── package.json, vite.config.ts, tsconfig.json
│   ├── src/
│   │   ├── App.tsx, main.tsx, copy.ts, format.ts, scale.ts, player.ts, flowLayers.ts, data/soroban_testnet.json, glossaryView.ts, example.ts, styles.css, report.css
│   │   ├── api/client.ts
│   │   ├── components/   ActivityTimeline.tsx, AddressMark.tsx, AnalysisForm.tsx, AnalysisHistory.tsx, ContractTransfersPanel.tsx, CoveragePanel.tsx, DecisionCard.tsx, DotMotif.tsx, ExampleCard.tsx, FlowGraph.tsx, FollowUpQuestions.tsx, GlossaryPage.tsx, Help.tsx, HeroInput.tsx, MonteCarloPanel.tsx, NetworkParametersPanel.tsx, NormalizationPanel.tsx, OutgoingPanel.tsx, PlanComparisonPanel.tsx, PlayerPanel.tsx, ProfilesPanel.tsx, RelationshipSummary.tsx, Report.tsx, SensitivityPanel.tsx, ShareView.tsx, StepCards.tsx, TestnetValidationPanel.tsx, TracePanel.tsx, motion.tsx
│   │   └── components/report/   Assumption.tsx, Cost.tsx, Evidence.tsx, Overview.tsx, Payments.tsx, ReportHeader.tsx, ToScale.tsx, drawings.tsx, ui.tsx   (the four result tabs: Overview, Payments, Cost, Evidence)
│   └── tests/   copy.test.ts, format.test.ts, glossary.test.ts, player.test.ts, scale.test.ts
├── contracts/reward_gate/   Soroban contract (lib.rs, test.rs)
└── demo/   scripts/ (discovery, experiment, demo and browser-check scripts), records/, experiments/, fixtures/, screens/
```

This listing was regenerated from the repository on 2026-12-31 (file names only; responsibilities are described in the sections of this document). It replaces the earlier proposed map, which no longer matched the code.

## 11. Suggested implementation sequence

0. Technical spike: Horizon coverage/pagination; funder and fee-payer evidence; contract-address support; Python–Soroban interactions; large-history limits. Document unsupported fields.
1. Normalized data model, payment counts, daily series, and observed relationships; test against known examples.
2. One scenario and cost breakdown, sensitivity and reproducibility tests, and Testnet feasibility.
3. All selected dashboard sections, follow-up questions, saved history, and comparison compatibility.
4. Evidence output, transaction links, and optional Soroban end-to-end test.
5. If time allows, sponsored-fee, new-account, and third-party-target scenarios.

Checks include successful/failed and different-asset operations; pagination and partial data; counting fees once; boundary periods; unknown relationships; cost monotonicity and deterministic calculation; observed/assumed graph labels; comparison warnings; unauthorized attestation; wrong campaign/period/unit; expired score; duplicate payments; and claim after refund.

## 12. Open technical decisions

- Exactly which contract and event types can be supported for contract addresses?
- What are source access and performance limits for large addresses?
- How reliably can the chosen source resolve fee-bump, account creation, and fee payer?
- How will transaction count, asset setup, returns, reserves, and fees work under actual Stellar rules for the chosen scenario?
- Which critical gaps must cause an attestor to refuse submission?
- What demo scale, team allocation, and delivery order fit available capacity?

## 13. Findings from Sprints 0–1 (Testnet, 2026-12-27; details in `DISCOVERY.md`)

- Horizon `/accounts/{id}/payments`: cursor pagination, `limit` max 200; `start_time`/`end_time` are **not** honored, so the `[start, end)` period is filtered client-side while walking newest-first. Failed transactions are excluded by default (the `transaction_successful` flag is still checked). The feed also contains other types (`create_account`, path payments, `invoke_host_function`); only `payment` is counted, others are reported as unsupported.
- Fees are per transaction and come from `/transactions/{hash}` (`fee_account`, `fee_charged`, fee-bump fields); the first-known funder comes from the account's first operation and is established only for `create_account` (sponsored creation is ambiguous).
- Contract activity: only SAC transfers via `asset_balance_changes` were observed; general contract support and x402 detection remain unverified.
- Python + `stellar-sdk` can simulate, sign, send and poll Soroban transactions on Testnet (spike contract and a SAC transfer). (Superseded in Sprint 5: the product contract now exists, see section 14.)
- Implemented module layout so far: `schemas/analysis.py`, `stellar/horizon_client.py`, `core/collector.py`, `core/activity.py`, `core/relationships.py`; `contract_client.py` and others in section 10 are not yet created.
- Open decisions partly answered: source access/performance limits for large addresses, muxed accounts, fee refunds and Mainnet behaviour are still unknown; fee lookups need an explicit bound in the API flow.

## 15. Sprint 6 additions (library only)

Scenarios `sponsored_fee`, `new_account`, `third_party_target` (`core/scenarios/`) share `evaluate_plan` and the `ExtraCosts` hook in `core/costs.py`; `stellar/sac_transfers.py` parses SAC transfers. None is connected to the API, evidence or metrics; see METHODOLOGY sections 16-19.

## 14. Reward-gate contract as built (Sprint 5, Testnet)

- `create_campaign` fixes target, beneficiary, token, reward, period `[start,end)`, claim deadline, attestor, policy hash, model version and cost unit, and deposits the reward from the creator atomically. The id is caller-chosen.
- `attest` (campaign attestor only, once per campaign, after the period ended, before expiry and deadline) must match target, period, policy hash, model version and unit. It stores the cost and evidence hash; the contract cannot check either.
- `claim` (beneficiary) pays once if the attestation is unexpired, the deadline has not passed and reward <= attested cost (example policy). `refund` (creator) is possible only after the deadline; refunded and claimed are final states.
- Cost is compared with the reward directly, so the attestor must express cost in the reward token's smallest unit; the unit is a label, not a conversion.
- Python: `backend/app/stellar/contract_client.py`; failures raise `ContractError`. Attestation is refused for evidence that is tampered, partial, failed or without an estimate. The server endpoint is not built. This is a trust-one-attestor design, not a safety proof.

## 17. Outgoing payments (DATA-10)

- `collect_payments` emits `outgoing` (payments sent by the target) from the same feed walk as the incoming payments: one request budget, one coverage status. `core/outgoing.py` derives returned amounts and the share; the result is `result.outgoing`, the coverage report has a separate `outgoing` block, and the evidence JSON carries `outgoing`. Design and decisions: `docs/DESIGN_OUTGOING_PAYMENTS.md`.

## 16. Explainability and comparison data (boundaries)

Boundaries for the backlog items COV-01, TRACE-01, PLAY-01, PLANCMP-01/02 and EXP-01..03. BACKLOG.md holds status; METHODOLOGY sections 21–25 describe what was built. All of these items are built; the endpoints are `GET /analyses/{id}/flow`, `GET /analyses/{id}/plan`, `POST /analyses/{id}/plan-comparison` and `POST /campaigns/{id}/attest`, and the evidence carries `coverage_report`, `calculation_trace`, `scenario_player` and `plan_comparison`.

- Observed versus assumed: every new output labels each value as observed (from the source), parameter, or assumed (scenario). Observed transactions never appear inside scenario steps.
- Coverage report (COV-01): extends the existing data-quality record and evidence source block with the requested period versus examined window, ledger range if obtainable (otherwise stated unavailable), applied limits and errors as structured fields. "Complete" requires verifiable period and pagination coverage under the collection rules; inaccessible fields are listed, not estimated.
- Calculation trace (TRACE-01): builds on existing plan steps, cost components (formula, inputs, intermediates, unit, basis, missing) and assumptions. Adds per-step operation and fee attribution, a labeled separation of observed fees (fee lookups on the target's incoming transactions) from scenario-estimated fees (which also cover funding, returns and consolidation, so they are not like-for-like), and explicit unknown inputs. Opportunity cost stays a whole-plan component.
- Scenario player data (PLAY-01): ordered, hypothetical steps with cumulative operations, and a cumulative fee only when the fee parameter is known; otherwise unknown. Served independently of the frontend; the frontend only steps through it.
- Plan comparison (PLANCMP-01/02): compares existing engine results on one observation. Plans lacking required parameters show no cost; non-comparable results are flagged; a lower estimate is named only among comparable, evaluated plans and is never a global minimum or a safety statement. It does not search for plans.
- Testnet experiment (EXP-01..03): one small, controlled, native-asset example executed with throwaway Testnet accounts. Expected operations and fees are recorded before execution. Results show that this example ran, not that the plan is minimal or applies on Mainnet; Testnet fees are not presented as Mainnet fees.
- API state: all endpoints listed in section 7 exist on `main`. The API has only an optional shared bearer token and no rate limiting; decide access before any public hosting.

## 18. Monte Carlo and contract transfers (MODEL-10, DATA-05)

- `core/montecarlo.py` is a pure function of a stored `ScenarioResult`, a seed, a sample count and bounds; it stores nothing. `POST /analyses/{id}/monte-carlo` and `GET /analyses/{id}/monte-carlo/defaults` serve it; `MonteCarloPanel` in the cost detail edits the bounds and the seed.
- `collect_payments` parses SAC transfers from the `invoke_host_function` records of the same walk (`CollectionResult.contract_transfers`); `core/contract_transfers.py` builds `result.contract_transfers`, copied into evidence 1.5. They never enter payments, activity, the scenario or coverage. `ContractTransfersPanel` shows them under the flow detail, apart from the payments.
- The history page can rank two or more selected analyses through `POST /analyses/batch-comparison` (REPORT-08); the backend decides which analyses are comparable.
