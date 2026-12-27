# Cost-to-Fake — Sprints and Subsprints

Product: Analyze existing Stellar activity and report scenario costs for selected metrics. The user decides; Soroban is optional.

Each subsprint targets one observable outcome. BACKLOG.md is the single source for task status; statuses are not duplicated here. If dependencies are missing, mark the task BLOCKED. No time or team estimate has been set. S5.4 is the core demo and does not require S5.1–S5.3; present Soroban separately if available.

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

### S5.4 — Core demo and delivery (DEMO-01)

**Goal and tasks:** Prepare real Testnet input, evidence, limitations, setup, and reporting demo; present Soroban separately if available.

**Dependencies:** UI-05, REPORT-01

**Acceptance criteria:** Clean setup instructions and verifiable transaction references exist; unsupported capabilities are explicit.

**Verification:** Clean-environment check or record the blocker.

**Scope boundary:** Implement only this outcome and directly required connections; do not mark other subsprints complete. Record status and notes in `DEMO-01`.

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

## Agent task template

Implement [subsprint] in `SPRINTS.md`. First read README, architecture, methodology, and [backlog ID]; preserve existing changes. Stay within this subsprint. Verify acceptance criteria and update the BACKLOG item with evidence and limitations. Report changed files, actual verification, and remaining blockers.
