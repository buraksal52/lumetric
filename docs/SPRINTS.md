# Lumetric — Sprints and Subsprints

Product: Analyze existing Stellar activity and report scenario costs for selected metrics. The user decides; Soroban is optional.

Each subsprint targets one observable outcome. BACKLOG.md is the single source for task status; statuses are not duplicated here. If dependencies are missing, mark the task BLOCKED. No time or team estimate has been set. S5.4 (backend demo, DEMO-BE) is the core demo and does not require S5.1–S5.3 or any UI task; S5.5 (dashboard demo, DEMO-UI) depends on the dashboard tasks. Present Soroban separately if available. Sprints 16–19 were added on 2026-12-29 and run stage by stage with approval after each (see their scope boundary). Sprints 7–10 were added on 2026-12-28; their order follows the dependencies in BACKLOG.md.

## Shared workflow and completion

1. Read README.md, ARCHITECTURE.md, METHODOLOGY.md, and the relevant backlog item; preserve existing changes.
2. Implement only the subsprint scope; do not add other scenarios or integrations on your own.
3. Verify acceptance criteria. If Testnet is unavailable, record evidence and the blocker.
4. Update the BACKLOG item with status, verification, result, and notes. Mark DONE only when all required criteria pass.
5. Report changes, actual verification, and remaining limitations.

## Sprint 0 — Discovery and skeleton

### S0.1 — Repository skeleton (DISC-01)

**Goal and tasks:** Read the README and architecture; preserve the existing repository state while creating a minimal backend/frontend/contract skeleton and secret-free example configuration.

**Dependencies:** —

**Acceptance criteria:** The structure and currently available startup commands are documented honestly; no private key is added.

**Verification:** Inspect directories and configuration; run relevant quick checks if available.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DISC-01`.

### S0.2 — Payment data discovery (DISC-02)

**Goal and tasks:** Use a small Testnet query to check target-payment fields, pagination, asset identification, and period coverage.

**Dependencies:** DISC-01

**Acceptance criteria:** Record source, example reference, available/missing fields, and limits.

**Verification:** Testnet response or evidence of an access blocker.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DISC-02`.

### S0.3 — Relationship and integration discovery (DISC-03)

**Goal and tasks:** Investigate funder, fee payer, contract activity, and Python–Soroban interaction through separate small experiments.

**Dependencies:** DISC-01

**Acceptance criteria:** Mark each topic verified/partial/unknown with evidence or blocker; do not invent unavailable data.

**Verification:** Per experiment, record result and Testnet reference or error.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DISC-03`.

## Sprint 1 — Data and activity

### S1.1 — Normalized data models (DATA-01)

**Goal and tasks:** Define analysis request, asset, payment-operation, and data-quality models.

**Dependencies:** DISC-02

**Acceptance criteria:** Represent network, UTC [start,end), asset type/code/issuer, identity, and unknown fields.

**Verification:** Model validation and boundary cases.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-01`.

### S1.2 — Collect target payments (DATA-02)

**Goal and tasks:** Collect supported classic payments with period, asset, and target filtering, pagination, and deduplication.

**Dependencies:** DATA-01

**Acceptance criteria:** Exclude failed and out-of-scope operations; disclose partial collection.

**Verification:** Controlled paginated records and a Testnet example if available.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-02`.

### S1.3 — Activity metrics and timeline (DATA-03)

**Goal and tasks:** Calculate volume, payment count, distinct payers, and daily metrics.

**Dependencies:** DATA-02

**Acceptance criteria:** Period-wide distinct payers are not a sum of daily counts; amounts retain precision.

**Verification:** Boundary-time, repeated-payer, and different-asset tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-03`.

### S1.4 — Relationships and flow data (DATA-04)

**Goal and tasks:** Produce available funder, fee-payer, and in-scope transfer relationships with source references.

**Dependencies:** DATA-02, DISC-03

**Acceptance criteria:** Unknowns are separate; an unobserved return is never emitted as an observed edge.

**Verification:** Known/unknown relationship fixtures and non-duplicated transaction-fee checks.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-04`.

## Sprint 2 — Scenario and cost

### S2.1 — First scenario contract (MODEL-01)

**Goal and tasks:** Define controlled-target plan steps, reproduced metrics, prerequisites, and parameters.

**Dependencies:** DATA-01

**Acceptance criteria:** Observations and assumptions are separate; do not claim a true minimum or validated feasibility.

**Verification:** Review the plan with a small example and a feasibility checklist.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-01`.

### S2.2 — Cost components (MODEL-02)

**Goal and tasks:** Calculate transaction/setup fees, other expenses, and capital opportunity cost using explicit units and no double counting.

**Dependencies:** MODEL-01

**Acceptance criteria:** Report intermediate values, units, rounding, and sources; do not treat recoverable principal as an expense.

**Verification:** Calculation fixtures, boundaries, and monotonicity tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-02`.

### S2.3 — Scenario result and missing inputs (MODEL-03)

**Goal and tasks:** Produce scenario result, assumptions, and validation/missing-input status.

**Dependencies:** MODEL-02

**Acceptance criteria:** Missing critical parameters are not presented as a complete estimate.

**Verification:** Complete and missing parameter tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-03`.

### S2.4 — Parameter sensitivity (MODEL-04)

**Goal and tasks:** Produce a separate result with changed parameters under the same data and scenario version.

**Dependencies:** MODEL-03

**Acceptance criteria:** The original record remains unchanged; changed and unchanged inputs are shown.

**Verification:** Repeated-input and parameter-change tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-04`.

## Sprint 3 — API, history, and report

### S3.1 — Analysis API flow (API-01)

**Goal and tasks:** Implement analysis creation and status/result endpoints.

**Dependencies:** DATA-03, MODEL-03

**Acceptance criteria:** Queued/collecting/analyzing/complete/partial/failed statuses reflect reality.

**Verification:** API success, partial-data, and failure tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `API-01`.

### S3.2 — SQLite analysis history (API-02)

**Goal and tasks:** Store and list inputs, versions, statuses, results, and parameters.

**Dependencies:** API-01

**Acceptance criteria:** Separate analyses and precise monetary values are preserved.

**Verification:** Save/read history and restart checks.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `API-02`.

### S3.3 — Evidence file (REPORT-01)

**Goal and tasks:** Produce evidence JSON with source coverage, identifiers, assumptions, intermediate calculations, and versions.

**Dependencies:** API-02

**Acceptance criteria:** Document canonical serialization/hash and accessible source references; do not claim the hash proves correctness.

**Verification:** Deterministic output and missing-record tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `REPORT-01`.

### S3.4 — Comparison and follow-up questions (REPORT-02)

**Goal and tasks:** Expose version/asset/coverage/parameter differences between analyses and provide observation-based template questions.

**Dependencies:** API-02

**Acceptance criteria:** Warn about incompatibilities; do not generate accusations or unsupported observations.

**Verification:** Different-version and unknown-observation tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `REPORT-02`.

## Sprint 4 — Dashboard

### S4.1 — Input and overview (UI-01)

**Goal and tasks:** Show address/period/asset form, metrics, and analysis status.

**Dependencies:** API-01

**Acceptance criteria:** Errors and partial data are visible; fixtures are not presented as real data.

**Verification:** Controlled user flow and status checks.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `UI-01`.

### S4.2 — Flow and relationships (UI-02)

**Goal and tasks:** Show observed/assumed edges and funder/fee-payer summaries.

**Dependencies:** DATA-04, API-01

**Acceptance criteria:** Observed-edge sources open; assumed edges are explicitly labeled and coverage/unknowns are visible.

**Verification:** Check both edge types and missing-data display on an example report.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `UI-02`.

### S4.3 — Timeline and data quality (UI-03)

**Goal and tasks:** Show daily activity chart and observed/assumed/missing panel.

**Dependencies:** DATA-03, API-01

**Acceptance criteria:** Daily distinct addresses are not period totals; a spike is not an accusation.

**Verification:** Date, empty-state, and partial-data displays.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `UI-03`.

### S4.4 — Cost and sensitivity display (UI-04)

**Goal and tasks:** Show cost breakdown, assumptions, and effects of changed parameters.

**Dependencies:** MODEL-04, API-01

**Acceptance criteria:** Unit and status are visible; estimate is not presented as a minimum or safety guarantee.

**Verification:** Check an example calculation and parameter change.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `UI-04`.

### S4.5 — Grant, questions, and history (UI-05)

**Goal and tasks:** Implement positive reward comparison, follow-up questions, and history/compatibility display.

**Dependencies:** REPORT-02, API-02

**Acceptance criteria:** The ratio is not fraud probability; warn on differences in rate, parameters, and versions.

**Verification:** Zero reward, different units, and incompatible analysis checks.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `UI-05`.

## Sprint 5 — Soroban and core demo

### S5.1 — Campaign and reward contract (CONTRACT-01)

**Goal and tasks:** Define campaign information, authorization, and reward-deposit flow.

**Dependencies:** DISC-03

**Acceptance criteria:** Target, beneficiary, asset, and period are fixed; rules are tested.

**Verification:** Contract unit tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `CONTRACT-01`.

### S5.2 — Attestation and claim (CONTRACT-02)

**Goal and tasks:** Bind authorized score to campaign/policy/period/unit and implement claim.

**Dependencies:** CONTRACT-01, REPORT-01

**Acceptance criteria:** Reject unauthorized, expired, mismatched, and duplicate payments.

**Verification:** Positive and negative contract tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `CONTRACT-02`.

### S5.3 — Refund and integration (CONTRACT-03)

**Goal and tasks:** Implement post-deadline refund and optional Python-service-to-Testnet flow.

**Dependencies:** CONTRACT-02

**Acceptance criteria:** Claim after refund is rejected; service errors are not returned as success.

**Verification:** Refund and end-to-end Testnet outcome.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `CONTRACT-03`.

### S5.4 — Backend demo and delivery (DEMO-BE; replaces the backend part of DEMO-01)

**Goal and tasks:** Prepare a backend-only demo: run one supported analysis on real Testnet input; produce the analysis result, evidence JSON and operation/transaction links; write clean setup steps and check them; state limitations and unsupported capabilities; document the Soroban flow (if present) in a separate section.

**Dependencies:** API-01, REPORT-01

**Acceptance criteria:** The backend demo can be followed without the dashboard. Setup instructions are clean and were tried, or the reason they were not is written. Verifiable transaction references exist. Unsupported capabilities are explicit. Anything not verified (clean-environment run, Testnet access) is stated as not verified.

**Verification:** Clean-environment check of the written steps, or record the blocker. Re-run the evidence hash check on the produced evidence file.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DEMO-BE`.

### S5.5 — Dashboard demo and delivery (DEMO-UI; replaces the dashboard part of DEMO-01)

**Goal and tasks:** Demonstrate the analysis flow through the dashboard built on the dashboard track; verify the dashboard works against the real API; prepare demo screens or a video flow.

**Dependencies:** UI-01, UI-02, UI-03, UI-04, UI-05, API-01, API-02

**Acceptance criteria:** The dashboard runs against the real API with real Testnet data (not fixtures presented as real). Demo screens or a video script exist. Limits and unverified parts are stated.

**Verification:** Run the dashboard against the local API and a real Testnet target; record what was checked and what was not.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DEMO-UI`.

## Sprint 6 — Additional scenarios: if time permits

### S6.1 — Sponsored-fee scenario (MODEL-05)

**Goal and tasks:** Add a separate plan defining accessible sponsorship prerequisites and costs.

**Dependencies:** MODEL-03

**Acceptance criteria:** Sponsorship conditions and validation status are explicit.

**Verification:** Sponsor access and alternative cost tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-05`.

### S6.2 — New-account scenario (MODEL-06)

**Goal and tasks:** Calculate account setup and reserve conditions as a separate plan.

**Dependencies:** MODEL-03

**Acceptance criteria:** Distinguish recoverable reserves from non-recoverable costs.

**Verification:** Setup-plan and cost tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-06`.

### S6.3 — Third-party target scenario (MODEL-07)

**Goal and tasks:** Evaluate a separate plan where the actor does not control target funds.

**Dependencies:** MODEL-03

**Acceptance criteria:** Assumptions and limits for non-recoverable amounts are explicit.

**Verification:** Calculation test without fund return.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-07`.

### S6.4 — Additional contract activity adapter (DATA-05)

**Goal and tasks:** Design an adapter only for contract/event types verified during discovery.

**Dependencies:** DISC-03, DATA-01

**Acceptance criteria:** Supported scope is concrete and unknowns visible; do not claim generic contract-address support.

**Verification:** Supported contract fixture and Testnet reference.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-05`.

## Sprint 7 — Integration and backend explainability

### S7.1 — Branch integration check (INT-01)

**Goal and tasks:** Record the state of `sprint-5-soroban` against `origin/main`, then (only after the user decides to integrate) reconcile them and run both test suites.

**Dependencies:** —

**Acceptance criteria:** A written difference list exists (features, endpoints, docs). If integration is performed, conflicts in docs/BACKLOG.md and docs/ARCHITECTURE.md are resolved without dropping any task result, and backend tests and the frontend build pass on the integrated branch.

**Verification:** `git diff` between the branches; backend `pytest`; frontend `npm test` and `npm run build` after integration.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `INT-01`.

### S7.2 — Coverage and missing-data report (COV-01)

**Goal and tasks:** Close the gaps in what the report says about data reach. Already present (do not rebuild): coverage status, pages fetched, records seen, partial reasons, unknown and unsupported fields, funder and fee-payer known/unknown records, source URL and collection time. Gaps to examine and fill if feasible: requested period versus the window actually examined (oldest and newest record reached), ledger range (evidence currently lists it as unknown), applied limits (page cap, per-page limit, lookup limits) and errors as structured fields, not only text.

**Dependencies:** DATA-02, API-01, REPORT-01

**Acceptance criteria:** A report states the requested period, the examined window, the source, the ledger range or the fact that it is unavailable, pagination status, applied limits and encountered errors. The word complete is used only when period and pagination coverage can be verified under the collection rules; inaccessible fields are listed, never estimated.

**Verification:** Fixture tests for complete, page-capped, source-error and empty-period cases; one live Testnet check of the new fields against an independent walk.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `COV-01`.

### S7.3 — Step-by-step calculation trace data (TRACE-01)

**Goal and tasks:** Make the origin of the total traceable. Already present (do not rebuild): plan steps with operation counts, cost components with formula, inputs, intermediate values, unit, basis and missing inputs, disclosed zero assumptions, and the assumptions list in the evidence. Gaps to examine and fill: attribute operations and the fee component to each plan step; show observed fees (from fee lookups) and scenario-estimated fees as separate, labeled values with a note on why they are not like-for-like; link each component to the steps and assumptions it uses; list unknown inputs explicitly.

**Dependencies:** MODEL-02, MODEL-03, REPORT-01

**Acceptance criteria:** From the report or API output a user can follow the total through steps, components, inputs and assumptions. Observed and estimated fees are separate. No unknown input appears as a silent zero.

**Verification:** Fixture tests: totals equal the sum of traced parts; missing input shown as unknown; observed fees unavailable or partial are labeled so. One live check.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `TRACE-01`.

### S7.4 — Scenario player data (backend) (PLAY-01)

**Goal and tasks:** Expose the existing scenario plan as ordered data a frontend can step through: index, step kind, description, operation count, amount if any, basis (assumed, parameter, observed) and cumulative operation count. Add a cumulative fee only when the fee parameter is known (cumulative operations x fee); otherwise report it as unknown. Step-level opportunity cost is not modeled and is reported as not available.

**Dependencies:** MODEL-01, MODEL-03

**Acceptance criteria:** Output is ordered and marked as assumed (hypothetical) at every step; it contains no observed transactions mixed into the steps. Unknown values are labeled unknown, not zero.

**Verification:** Fixture tests for native and issued assets, missing fee, zero payments; response matches the plan used for the total.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `PLAY-01`.

### S7.5 — Scenario plan comparison library (PLANCMP-01)

**Goal and tasks:** Compare existing scenario results on the same observation: controlled_target, sponsored_fee, new_account, third_party_target. Do not rewrite these engines. Needs an adapter because sponsored_fee returns its own result type. Each row shows plan name, version, cost, unit, data status, assumptions, validation status and missing inputs.

**Dependencies:** MODEL-03, MODEL-05, MODEL-06, MODEL-07

**Acceptance criteria:** A plan with a missing required parameter shows no cost. Results that are not directly comparable (different cost meaning, such as sponsor-borne fees or different data status) are flagged. A lower estimate is named only among compared, comparable plans, with wording that it is not a global minimum or a safety guarantee.

**Verification:** Unit tests: missing parameter, partial data, sponsor split, mixed units, only one comparable plan.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `PLANCMP-01`.

### S7.6 — Plan comparison output (API and evidence) (PLANCMP-02)

**Goal and tasks:** Expose plan comparison through the API and include it in the evidence, with the Sprint 6 scenarios reachable from an analysis (parameters supplied by the caller).

**Dependencies:** PLANCMP-01, API-01, REPORT-01, INT-01

**Acceptance criteria:** Output matches PLANCMP-01 rules, is deterministic, and is part of the hashed evidence when requested. Missing parameters yield `missing_inputs`, not numbers.

**Verification:** API tests with fixtures; one live Testnet run.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `PLANCMP-02`.

## Sprint 8 — Testnet scenario experiment

### S8.1 — Testnet experiment: preconditions and plan export (EXP-01)

**Goal and tasks:** Define the preconditions and the exact transaction plan of one small, controlled, native-asset controlled_target example: accounts and funding source, observation values used, scenario parameters, expected operation count and expected fees, how results will be recorded. Provide a script or export that turns the engine's plan into this list without touching the network.

**Dependencies:** MODEL-01, MODEL-03, DISC-03

**Acceptance criteria:** A reviewer can read the planned transactions, preconditions and expected numbers before anything runs. Testnet only; no real funds. Issued assets are out of scope unless added as a separate task.

**Verification:** Run the export on the example observation and compare its counts with the engine's total operations.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `EXP-01`.

### S8.2 — Testnet experiment: execute the plan (EXP-02)

**Goal and tasks:** Run the planned funding, payments, returns and consolidation with controlled Testnet accounts; record network, dates, transaction ids and outcomes.

**Dependencies:** EXP-01

**Acceptance criteria:** Every executed step has a transaction id and result recorded. Failures are recorded as failures. Only Testnet is used; throwaway keys are never stored in the repository.

**Verification:** Horizon lookup of each recorded transaction.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `EXP-02`.

### S8.3 — Testnet experiment: estimate versus observed (EXP-03)

**Goal and tasks:** Compare expected and observed operation counts and fees (`fee_charged` per transaction), explain differences, and update the scenario feasibility wording honestly.

**Dependencies:** EXP-02, DATA-04

**Acceptance criteria:** A written comparison exists with every difference explained or marked unexplained. The report states that Testnet fees are not Mainnet fees and that one working example does not show a minimum cost or cover other attacks.

**Verification:** Independent recomputation of observed totals from Horizon.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `EXP-03`.

## Sprint 9 — Dashboard additions (frontend, dashboard track)

### S9.1 — Dashboard: coverage and missing-data view (COV-UI)

**Goal and tasks:** Show the COV-01 data in the dashboard, separate from scenario assumptions.

**Dependencies:** COV-01, UI-03

**Acceptance criteria:** Requested period, examined window, source, ledger range (or unavailable), pagination, limits, errors and the complete/partial/failed reason are visible; partial data is never labeled complete.

**Verification:** Browser check with complete, partial, failed and empty examples.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `COV-UI`.

### S9.2 — Dashboard: calculation trace view (TRACE-UI)

**Goal and tasks:** Show the trace: steps, components, formulas, inputs, observed versus estimated fees, assumptions and unknowns.

**Dependencies:** TRACE-01, UI-04

**Acceptance criteria:** A user can follow the total from the screen; unknown inputs are not shown as zero; observed and estimated fees are visibly separate.

**Verification:** Browser check with a complete result and a missing-input result.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `TRACE-UI`.

### S9.3 — Dashboard: scenario player (PLAY-UI)

**Goal and tasks:** Let the user step through the plan with previous/next controls. Observed transactions and hypothetical steps are shown separately. No animation engine is required.

**Dependencies:** PLAY-01, UI-02

**Acceptance criteria:** Every step is labeled hypothetical; first and last step behave correctly; unknown cumulative values are shown as unknown.

**Verification:** Browser check of stepping, first/last step and a missing-fee case.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `PLAY-UI`.

### S9.4 — Dashboard: plan comparison view (PLANCMP-UI)

**Goal and tasks:** Show the plan comparison table with assumptions and validation status.

**Dependencies:** PLANCMP-02, UI-04

**Acceptance criteria:** Missing-parameter plans show no cost; non-comparable rows are flagged; the lowest-estimate wording follows PLANCMP-01.

**Verification:** Browser check with one missing-parameter plan and one non-comparable plan.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `PLANCMP-UI`.

## Sprint 10 — Optional API connections

### S10.1 — Flow endpoint decision (API-03)

**Goal and tasks:** Decide whether `GET /analyses/{id}/flow` is needed. It is listed in ARCHITECTURE section 7 and absent on both branches; the dashboard on `origin/main` reads flow data from the analysis record. Either implement it with source-referenced observed edges and separately marked assumed steps, or correct the architecture sketch.

**Dependencies:** DATA-04, API-01, INT-01

**Acceptance criteria:** The decision is recorded. If implemented: observed and assumed edges are separate and source links resolve. If dropped: ARCHITECTURE section 7 no longer lists it.

**Verification:** API test with fixtures, or a documentation consistency check.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `API-03`.

### S10.2 — Optional attestation endpoint (CONTRACT-04)

**Goal and tasks:** Add `POST /campaigns/{id}/attest` for authorized integration only, using the existing Python contract client and evidence rules (refuse unless evidence verifies and is complete).

**Dependencies:** CONTRACT-03, REPORT-01

**Acceptance criteria:** An unauthorized call is rejected; a partial or tampered evidence file never produces a submission; contract errors are returned as errors.

**Verification:** API tests with a fake RPC server; one Testnet run.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `CONTRACT-04`.

## Sprint 11 — Hardening of known gaps

### S11.1 — Restart recovery of interrupted analyses (HARD-01)

**Goal and tasks:** Analyses left in queued, collecting or analyzing when the server stopped must not stay in a non-terminal state forever. On startup mark them failed with a clear reason (an interrupted analysis is never silently re-run or shown as complete) and let the user start a new one.

**Dependencies:** API-02

**Acceptance criteria:** After a restart no analysis remains non-terminal because of the restart; the failure reason says it was interrupted; finished analyses are untouched.

**Verification:** Repository and API tests including a real restart with the SQLite file; one live uvicorn stop and start.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `HARD-01`.

### S11.2 — Optional API authentication (HARD-02)

**Goal and tasks:** Add an optional bearer-token check for all analysis and campaign endpoints, enabled by an environment variable, with /health open; make the dashboard development proxy able to send the token.

**Dependencies:** API-01

**Acceptance criteria:** With the variable set, requests without the right token get 401 and nothing is created; without it behavior is unchanged; the token never appears in responses or logs.

**Verification:** API tests for both modes; dashboard build; a live run through the Vite proxy with and without the token.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `HARD-02`.

### S11.3 — Source resilience and rate-limit measurement (HARD-03)

**Goal and tasks:** Measure the rate-limit headers Horizon returns and make the client retry HTTP 429 and transient 5xx responses with bounded backoff (honoring Retry-After); when retries are exhausted it still raises an error so the analysis is partial or failed, never complete.

**Dependencies:** DATA-02

**Acceptance criteria:** Retry behavior is tested with a fake transport; exhausted retries raise HorizonError; the measured limits are recorded with date and endpoint.

**Verification:** Unit tests with a fake HTTP transport; a live read of the rate-limit headers.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `HARD-03`.

### S11.4 — Verify unverified source cases (HARD-04)

**Goal and tasks:** Verify, with real data, the cases that were listed as unverified: a payment to a muxed address, an issued asset analyzed end to end, a busy address (page cap and timing), and a read-only analysis on the public network. Record what happened and fix defects found.

**Dependencies:** DATA-03, HARD-03

**Acceptance criteria:** Each case has a recorded result with evidence (transaction ids or timings); defects found are fixed or recorded; results are not generalized beyond what was run.

**Verification:** Live Testnet runs (muxed, issued asset, busy address) and a read-only public-network run; tests for any fix.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `HARD-04`.

### S11.5 — Dashboard form and narrow-screen checks (HARD-05)

**Goal and tasks:** Extend the headless-browser check to fill and submit the analysis form and to view the report at a phone width.

**Dependencies:** UI-01, DEMO-UI

**Acceptance criteria:** The form submission creates an analysis through the page and reaches the report; the report at 390 px wide has no horizontal overflow; failures are recorded.

**Verification:** Headless Chrome script (DevTools Protocol) against the running backend and Vite server.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `HARD-05`.

## Sprint 12 — Report and decision layer

### S12.1 — Metric glossary (REPORT-03)

**Goal and tasks:** Add a versioned glossary (what it measures, how it is calculated, how to read it, what it does not mean) for every displayed metric; show it in the dashboard and embed it in the evidence JSON.

**Dependencies:** REPORT-01, UI-05

**Acceptance criteria:** Every displayed metric has an entry; no entry claims fraud, a user count, a minimum or safety.

**Verification:** Coverage test over displayed metric keys; evidence hash changes with the glossary version; browser check.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `REPORT-03`.

### S12.2 — Decision summary card (REPORT-04)

**Goal and tasks:** Add a top-of-report card: summary sentence, reward-to-estimate ratio, attacker net margin under assumptions, supported reward ceiling, and a status band from editable example thresholds.

**Dependencies:** MODEL-03, UI-05, REPORT-03

**Acceptance criteria:** Thresholds are labeled as an example policy and recorded in the evidence; missing or partial estimates show "cannot decide"; the card is not a fraud verdict.

**Verification:** Band boundary, zero reward, missing estimate, unit-without-rate and partial-data tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `REPORT-04`.

### S12.3 — Key findings (REPORT-05)

**Goal and tasks:** Generate 3–5 neutral, rule-based findings from known observations only.

**Dependencies:** REPORT-02

**Acceptance criteria:** Each finding cites its observation and evidence fields; no accusations; nothing about unknown relationships.

**Verification:** Fixture tests with banned-word and unknown-observation checks.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `REPORT-05`.

### S12.4 — Confidence level (REPORT-06)

**Goal and tasks:** Derive High/Medium/Low from coverage, missing or assumed parameters, conversion origin and `feasibility_validated`, and list the reasons.

**Dependencies:** MODEL-03, DATA-02

**Acceptance criteria:** Partial data is never High; unvalidated feasibility caps at Medium.

**Verification:** Table-driven combination tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `REPORT-06`.

### S12.5 — Report layout (UI-06)

**Goal and tasks:** Reorder the report: decision card, findings and confidence first; existing panels as collapsible details.

**Dependencies:** REPORT-03, REPORT-04, REPORT-05, REPORT-06

**Acceptance criteria:** Panels that do not inform the reward decision are removed or collapsed; observed, assumed and missing stay separate.

**Verification:** Browser checks on complete, partial, failed and missing-input states, including 390px width.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `UI-06`.

## Sprint 13 — Model credibility and data

### S13.1 — Account-acquisition cost and attacker profiles (MODEL-08)

**Goal and tasks:** Add per-account acquisition cost as an explicit parameter and low/base/high profile presets using the existing sensitivity mechanism.

**Dependencies:** MODEL-04, UI-04

**Acceptance criteria:** Scenario version is bumped and older analyses are flagged not comparable; zero stays a disclosed assumption; the report states that the reward size drives the ratio on Stellar.

**Verification:** Cost fixtures with and without acquisition cost; presets match manual sensitivity runs.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-08`.

### S13.2 — Mainnet read-only and live network parameters (DATA-06)

**Goal and tasks:** Allow Mainnet read-only analysis and fetch base fee and reserve from Horizon with source and timestamp.

**Dependencies:** DATA-02, API-01

**Acceptance criteria:** No contract flow on Mainnet; large addresses end partial with a reason; limits recorded; nothing claimed beyond tested addresses.

**Verification:** Live Mainnet analysis of a small public address; partial run on a large address.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-06`.

### S13.3 — Testnet plan execution and estimate vs actual (MODEL-09)

**Goal and tasks:** Execute a controlled-target plan on Testnet with throwaway keys and compare actual fees and operations with the estimate.

**Dependencies:** MODEL-03, DISC-03, EXP-03

**Acceptance criteria:** `feasibility_validated` is true only for tested conditions with transaction references; deviation is reported; no minimum is claimed.

**Verification:** References resolve on Horizon; actual fee sum equals an independent sum.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-09`.

## Sprint 14 — Demo and delivery

### S14.1 — Two-target Testnet demo (DEMO-02)

**Goal and tasks:** Build two synthetic Testnet targets with equal volume and different structure; show the different reports; show the contract flow separately if available.

**Dependencies:** DEMO-BE, DEMO-UI, REPORT-04, UI-06

**Acceptance criteria:** Data labeled synthetic; scripts reproducible; transaction references listed; recording exists.

**Verification:** Clean-environment script run; compare reports and evidence hashes.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DEMO-02`.

### S14.2 — Naming and documentation alignment (DOC-01)

**Goal and tasks:** One product name everywhere; update README, ROADMAP, BACKLOG, ARCHITECTURE and METHODOLOGY; add an "intentionally not done" list.

**Dependencies:** DEMO-02

**Acceptance criteria:** No document claims more than the backlog verifies; names are consistent.

**Verification:** Read-through against BACKLOG; search for old names.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DOC-01`.

### S14.3 — Shareable report view (REPORT-07)

**Goal and tasks:** Read-only report view or print layout with limitations and evidence hash.

**Dependencies:** REPORT-01, UI-06

**Acceptance criteria:** Limitations and hash disclaimer are visible; access rules documented.

**Verification:** Open for complete and partial analyses.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `REPORT-07`.

## Sprint 15 — Deferred ideas: only if time remains

### S15.1 — Monte Carlo ranges (MODEL-10)

**Goal and tasks:** Sample parameter distributions to show a cost range.

**Dependencies:** MODEL-08

**Acceptance criteria:** Distributions and seed are recorded; results reproducible.

**Verification:** Same seed gives the same result.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `MODEL-10`.

### S15.2 — Batch comparison of addresses (REPORT-08)

**Goal and tasks:** Analyze several addresses and rank them by reward-to-estimate ratio.

**Dependencies:** REPORT-04

**Acceptance criteria:** Incompatible analyses are not ranked together.

**Verification:** Compatible and incompatible batch tests.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `REPORT-08`.

### S15.3 — Structural signals panel (DATA-07)

**Goal and tasks:** Supporting signals (payer clusters, amount roundness, return loops, time of day).

**Dependencies:** DATA-04

**Acceptance criteria:** Signals are never presented as a verdict.

**Verification:** Fixture tests with and without the pattern.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-07`.


## Sprint 16 — Plain-language glossary

### S16.1 — Glossary: plain-language fields and missing entries (GLOS-01)

**Goal and tasks:** Add `short` (one plain sentence) and `why` (why a grant or cashback decision-maker cares) to every glossary entry; the existing measures / calculated / read / not_mean fields stay as 'Details'. Add the missing entries: stroop, Horizon, base reserve, lock days, annual rate, the four scenarios (controlled target, sponsored fee, new account, third-party target), coverage complete / partial, fee-bump and sponsorship, low / base / high example profiles, example policy, and the observed / assumed / unknown distinction (most important). Give the `amount_roundness` signal a glossary key. Update FIELDS, the Help component and GLOSSARY_VERSION.

**Dependencies:** REPORT-03, REPORT-04, DATA-07

**Acceptance criteria:** Every entry has non-empty `short` and `why`; the four entries named above exist; every glossary key used by a finding, a signal or a dashboard component resolves (including `amount_roundness`); wording never claims fraud, identity, intent, ownership, a proven minimum or a safety guarantee; the observed / assumed / unknown entry says an unknown value is never filled in. The new wording is shown to the user before it is final. The evidence hash changes with the glossary version; the effect on stored analyses (their embedded glossary keeps the old version) is stated in the Result.

**Verification:** Tests: field-completeness and banned-word test extended to `short` and `why`; key-resolution test over signals, findings and component sources; version bump changes the evidence hash; frontend `npm test`, `tsc`, build; browser check of a '?' panel showing short, why and the collapsed Details.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `GLOS-01`. Stop after the stage and wait for the user's approval; no commit or push.

### S16.2 — Glossary page (GLOS-02)

**Goal and tasks:** `#/glossary` page: searchable, grouped Observed / Assumed / Decision, with a 'see all' link from every '?' panel. Each entry needs a group; the grouping is part of the glossary data.

**Dependencies:** GLOS-01

**Acceptance criteria:** Every entry belongs to exactly one group; search matches label, short and why; a '?' panel links to the page and the page can open on an entry; the page works without an analysis loaded.

**Verification:** Tests: every entry has a valid group; a frontend test for the search and grouping function; browser check of search, groups and the link from a '?' panel.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `GLOS-02`. Stop after the stage and wait for the user's approval; no commit or push.

## Sprint 17 — More signals from stored data

### S17.1 — New signals from stored data (SIG-01)

**Goal and tasks:** Add descriptive signals computed from data already stored (no new API call), each with its own threshold, recorded in THRESHOLDS as a policy choice and not a scientific limit: exact repeat of the same amount (separate from roundness); payments per transaction and clustering in the same ledger (payment_count / transactions_total); regularity of the time between payments; new versus returning payers (daily cumulative payer growth, share that paid only once); payer concentration (top-3 share and HHI next to the existing top-1); fee paid by the target itself (fee_account equals target). Use the existing `pattern_present`, `MIN_PAYMENTS` (too_few_payments) and `not_determinable` logic. Bump SIGNALS_VERSION; add a glossary entry per signal.

**Dependencies:** DATA-07, GLOS-01

**Acceptance criteria:** Each threshold is agreed with the user before it is implemented. A signal with too little or unknown data is not_determinable or too_few_payments, never guessed; integer / Decimal arithmetic only; no score, colour, flag or address label; each new signal has a glossary entry; wording does not state intent, identity or ownership.

**Verification:** Fixture tests per signal with and without the pattern, at the exact threshold and just either side, with too few payments, with missing data (not_determinable), a banned-word check, and float-free output. The effect on stored analyses is stated: signals are recomputed on read, so old records show the new signals and the evidence hash of stored analyses is unchanged.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `SIG-01`. Stop after the stage and wait for the user's approval; no commit or push.

### S17.2 — Imitation cost normalization (NORM-01)

**Goal and tasks:** Show the estimated cost per unit of observed volume and per payer account, from the stored estimate and observations. The batch comparison shows both next to the ranking.

**Dependencies:** MODEL-03, REPORT-08

**Acceptance criteria:** Both values are exact Decimal / integer with a stated rounding; they are not shown when the estimate is missing or the volume or payer count is zero or unknown; the text says it is the cost of one modeled plan under stated assumptions, not a proven minimum.

**Verification:** Tests: values for a complete fixture, missing estimate, zero volume, unknown payer count; batch comparison includes the values and ranking is unchanged; no floats.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `NORM-01`. Stop after the stage and wait for the user's approval; no commit or push.

### S17.3 — Findings: categories, signal strip and finding cap (FIND-01)

**Goal and tasks:** Group findings into Concentration / Timing / Money trail / Accounts; add a compact signal strip at the top of the report (present / not seen / cannot be determined); decide, with the user, how the MAX_FINDINGS = 5 cap stops hiding new findings. Bump FINDINGS_VERSION; add glossary entries.

**Dependencies:** SIG-01, NORM-01, REPORT-05

**Acceptance criteria:** The cap decision is approved by the user before implementation. Every finding has a category; no finding is made from unknown data; the strip shows one neutral state per signal and no colour that implies a judgement; the strip and the findings agree with the signals endpoint.

**Verification:** Tests: category assignment, the agreed cap behaviour (a flagged finding is never dropped silently), banned-word check, strip states for present / not seen / not_determinable; frontend tests and a browser check of the strip. Effect on stored analyses: findings are recomputed on read; the embedded `key_findings` of a stored evidence file keeps its old version.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `FIND-01`. Stop after the stage and wait for the user's approval; no commit or push.

## Sprint 18 — Fields from calls already made

### S18.1 — Fields from calls already made (DATA-08)

**Goal and tasks:** Keep fields the collector already fetches: the payer account's age (created_at of the first operation, compared with its first counted payment; saved from `_lookup_funder`), the payer's opening balance from the same create_account record compared with what it paid the target, and memo use (none / always the same / unique) from the fee-payer transaction records already fetched. The glossary says a memo is normal on exchange deposits. Update the schema, evidence version, METHODOLOGY and glossary.

**Dependencies:** DATA-04, SIG-01

**Acceptance criteria:** Missing data stays `unknown`; no new API call is added; the memo and age values are described, never interpreted; the opening balance is described as the value at account creation, not the current balance; METHODOLOGY documents the fields and their limits.

**Verification:** Offline fixture tests for each field present and absent; a test that no extra HTTP request is made; evidence verifies and its version is bumped; records stored before this task show `unknown` and keep verifying.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-08`. Stop after the stage and wait for the user's approval; no commit or push.

## Sprint 19 — Outgoing payments

### S19.1 — Outgoing payments: design (DATA-09)

**Goal and tasks:** Written design only, for the user's approval: the collector change to also read payments sent by the target, the limits, what happens when a limit is reached, and the new meaning of coverage complete.

**Dependencies:** DATA-02, DATA-08

**Acceptance criteria:** The design states the paging and page limits, the behaviour at a limit (partial with a reason, never complete), how incoming and outgoing coverage are reported separately, the effect on stored analyses, and the effect on METHODOLOGY, ARCHITECTURE, README and the glossary. The user approves before implementation starts.

**Verification:** No code. Verification is the user's approval recorded in the Notes.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-09`. Stop after the stage and wait for the user's approval; no commit or push.

### S19.2 — Outgoing payments: implementation (DATA-10)

**Goal and tasks:** Implement the approved design: payments from the target to its payers, the returned share (to payers divided by from payers), and the net remaining volume; the return-loops signal uses them. Update METHODOLOGY, ARCHITECTURE, README and the glossary; observed edges and assumed scenario steps are visibly separate in the UI.

**Dependencies:** DATA-09

**Acceptance criteria:** Coverage complete means what the approved design says and is documented; a reached limit gives partial with a reason; return_loops is not_determinable only when outgoing data is missing or truncated; integer arithmetic; wording describes money movement, not intent.

**Verification:** Offline fixture tests: no outgoing payments, full return, partial return, truncated outgoing data, mixed assets; coverage tests; the evidence hash and version; browser check of the flow view with observed and assumed items; a live read-only Testnet or public-network check, or the blocker recorded.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DATA-10`. Stop after the stage and wait for the user's approval; no commit or push.

## Sprint 20 — Hackathon preparation (staged, user-approved plan of 2026-12-31)

The user accepted the Stage 0 review and works stage by stage: stop after each stage, report, and wait for approval; no commit, push or pull request unless the user says so. Decisions recorded on 2026-12-31: (1) Monte Carlo stays under "Advanced" with a neutral name, no further modelling; (2) DEMO-02 is regenerated after S20.4 on today's Testnet with new accounts, and the 2026-12-28 records are kept as a dated archive; (3) side-by-side comparison is a separate endpoint and the period comparison is not changed; (4) the Soroban flow is explained and linked to recorded Testnet transactions, never triggered from the browser, and nothing is presented as live unless it was checked; (5) recorded demo data may be imported, with the original evidence file and hash kept as is and any recomputed output stored and labelled as derived; (6) small edits in the UI-07/UI-08 files are allowed; (7) the confidence label is shown as Estimate support: Strong / Moderate / Limited, rule-based. Also: assumed return arrows in the flow must come from real plan data; SAC transfers are judged from the current code; a source link is attached to a finding only when it supports that finding; test counts are written only when run, earlier results as dated records.

### S20.1 — Documents, main sentence and estimate support (HACK-01)

**Goal and tasks:** Make the documents agree with the code and the Testnet records; state the main result as a selected-metrics, hypothetical-plan estimate; show the confidence label as Estimate support with its limits; update the glossary.

**Dependencies:** none

**Acceptance criteria:** The first lines of METHODOLOGY match the executed Testnet records and their limits; the overview sentence names the plan, the selected metrics and the amount and says it is not evidence of what happened and not a minimum; the label is called Estimate support (Strong / Moderate / Limited), is described as rule-based and is not described as a probability or guarantee; stored codes and the endpoint are unchanged; the glossary entry is updated with a version bump.

**Verification:** Backend and frontend tests, type check and build; headless Chrome on the overview, evidence tab and share view at 1440 and 390 px.

**Scope boundary:** Implement only this outcome; do not mark other subsprints complete. Record status in `HACK-01`.

### S20.2 — Coverage summary and finding-to-evidence path (HACK-02)

**Goal and tasks:** A short "what this analysis covers" view (network, address, period, asset, supported and unsupported operation types, pagination limits, partial or unknown data, source) and, per finding, a path observation → data used → calculation or assumption → limits → source transactions, with a source link only where it supports the finding.

**Dependencies:** S20.1

**Acceptance criteria:** Observed, calculated and assumed items are visibly separate; unreachable or missing sources are stated; a finding with no direct source link shows the general source field and the limitation.

**Verification:** Browser check on complete, partial, zero-payment and fee-unknown results.

**Scope boundary:** Implement only this outcome. Record status in `HACK-02`.

### S20.3 — Layered flow view tied to the plan (HACK-03)

**Goal and tasks:** Extend the flow view with observed incoming payments, an observed layer of supported payments sent by the target, and assumed plan steps drawn differently and linked to the step player; aggregate beyond the shown limit; remove decorative arrows that real plan data does not support.

**Dependencies:** S20.2 (shared source-link component)

**Acceptance criteria:** Every drawn relationship comes from stored observations or from a plan step; clicking an observed item opens its source links, clicking an assumed item names the assumption; layers can be switched off; limits and unsupported outgoing types are stated; keyboard use, reduced motion and 390 px work.

**Verification:** Unit tests on the layer data; browser check including keyboard and reduced motion.

**Scope boundary:** Implement only this outcome. Record status in `HACK-03`.

### S20.4 — Two targets side by side (HACK-04)

**Goal and tasks:** `POST /analyses/side-by-side` with written comparability rules and a side-by-side screen that opens the detailed reports.

**Dependencies:** S20.3

**Acceptance criteria:** The rules separate blocking differences from warnings and are shown to the user; the same period length is required in the first version because per-period totals of different lengths are not like for like; different targets are allowed; the period comparison is unchanged; synthetic or controlled Testnet data is labelled on screen.

**Verification:** Backend tests for compatible, different asset, different network, different period length and different scenario or parameters; browser check.

**Scope boundary:** Implement only this outcome. Record status in `HACK-04`.

### S20.5 — Assumption lab and Testnet validation card (HACK-05)

**Goal and tasks:** Before/after stacked cost bars with changed and unchanged inputs and the source of units and conversion rates, shown only for scenarios that support it; a card for the recorded Testnet runs (expected against observed, what cannot be observed, links, what is covered) that separates the recorded run from anything verified live today; rename the Monte Carlo panel neutrally and place it under Advanced.

**Dependencies:** S20.1

**Acceptance criteria:** A what-if does not change the saved analysis or the evidence hash; every control changes the result or is reported as having no effect for that scenario; missing inputs give no result; the recorded and live checks are not mixed.

**Verification:** Backend test that each control is effective or inert; evidence hash before and after a what-if; browser checks.

**Scope boundary:** Implement only this outcome. Record status in `HACK-05`.

### S20.6 — Next steps after the decision card and the Soroban explanation (HACK-06)

**Goal and tasks:** Show what the user can do next (ask for more information, inspect sources, try other assumptions, hand over for manual review) and explain the optional Soroban flow: off-chain analysis, single attestor, on-chain policy; Testnet only; recorded transaction links; no browser-triggered attestation; no claim that the contract verifies history or the calculation; a warning about false positives.

**Dependencies:** S20.2, S20.5

**Acceptance criteria:** Trust model and Testnet/Mainnet status are explicit; recorded transactions are labelled as recorded; nothing says the contract or the links were checked live unless they were.

**Verification:** Browser check; read-only Horizon check of the linked transactions, recorded with its date.

**Scope boundary:** Contract logic is not changed. Record status in `HACK-06`.

### S20.7 — Demo resilience and delivery (HACK-07)

**Goal and tasks:** Regenerate DEMO-02 (archive the old records), a recorded-data import for offline use that keeps original evidence and hashes and labels recomputed output as derived, updated screenshots, GIF and scripts, README steps for judges, Testnet-reset rebuild steps and a short narration.

**Dependencies:** S20.1 to S20.6

**Acceptance criteria:** Live and recorded data are never presented alike; hash differences are explained on screen; partial and no-estimate cases are explained; failed Testnet access or friendbot is reported.

**Verification:** Fresh-clone style run of the README steps, browser checks on the demo flow, recomputation of the recorded hashes.

**Scope boundary:** Implement only this outcome. Record status in `HACK-07`.

## Agent task template

Implement [subsprint] in `SPRINTS.md`. First read README, architecture, methodology, and [backlog ID]; preserve existing changes. Stay within this subsprint. Verify acceptance criteria and update the BACKLOG item with evidence and limitations. Report changed files, actual verification, and remaining blockers.
