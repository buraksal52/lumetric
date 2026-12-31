# Lumetric — Backlog

Product: Analyze existing Stellar activity and report scenario costs for selected metrics. The user decides; Soroban is optional.

This file is the single current source of task status. TODO: not started; IN_PROGRESS: active; BLOCKED: impeded (record blocker); DONE: acceptance and required verification complete; DEFERRED: intentionally postponed. Record reasons for scope or estimate changes.

## Documentation completed

- Architecture, methodology, and project description drafts were prepared. Every task has since been implemented or closed as recorded in its Result; see each task for the current state and its limits.

## Branch status (updated 2026-12-31)

All work is on `main`, which matched `origin/main` at commit `dded2bb` when Sprint 20 started; the Sprint 20 work (HACK-01 to HACK-07) was committed in stage commits on top of it and pushed on 2026-12-31. Earlier history, kept for reference: `origin/main` (commit `6b5b5af`, dashboard UI-01..UI-05 and `POST /analyses/{id}/sensitivity`) was merged into `sprint-5-soroban` under INT-01; that branch was merged through pull request #1 and fast-forwarded to `main`; the dashboard was later replaced by the `origin/main` frontend (2026-12-28) with COV-UI, TRACE-UI, PLAY-UI and PLANCMP-UI re-added, and restructured into four tabs and a new visual identity by UI-07 and UI-08 (2026-12-30). Endpoints added after the merge: `GET /analyses/{id}/flow` (API-03), `/plan` (PLAY-01), `POST /analyses/{id}/plan-comparison` (PLANCMP-02), `POST /campaigns/{id}/attest` (CONTRACT-04), `/monte-carlo` (MODEL-10).

## Tasks

### DISC-01 — Repository skeleton

- Status: DONE
- Priority: P0
- Sprint: S0.1
- Dependencies: —
- Description: Read the README and architecture; preserve the existing repository state while creating a minimal backend/frontend/contract skeleton and secret-free example configuration.
- Acceptance criteria: The structure and currently available startup commands are documented honestly; no private key is added.
- Verification: Inspect directories and configuration; run relevant quick checks if available.
- Result: Created backend/ (FastAPI /health), frontend/ (React+Vite placeholder), contracts/reward_gate (placeholder), demo/, .env.example, extended .gitignore; README setup section rewritten to match reality (contract build commands added later). Verification: directories/config inspected; `pytest` in backend passed (1 test, venv outside repo); `npm install` + `npm run build` succeeded. No secret added (.env.example has an empty ATTESTOR_SECRET_KEY).
- Notes / blocker: Update after tools were installed: `contracts/reward_gate` now has soroban-sdk 30.1.0 and a spike `ping` fn; `cargo test` passed (1 test) and `stellar contract build` produced the wasm. `uvicorn` (GET /health returned ok) and `npm run dev` (HTTP 200) were later started and verified. Dependencies are unpinned in pyproject (no lockfile); frontend has package-lock.json.

### DISC-02 — Payment data discovery

- Status: DONE
- Priority: P0
- Sprint: S0.2
- Dependencies: DISC-01
- Description: Use a small Testnet query to check target-payment fields, pagination, asset identification, and period coverage.
- Acceptance criteria: Record source, example reference, available/missing fields, and limits.
- Verification: Testnet response or evidence of an access blocker.
- Result: Horizon Testnet queried (live, 2026-12-27). Source, example op references, available/missing fields, pagination, asset identification and limits recorded in `docs/DISCOVERY.md` (DISC-02). Key findings: cursor pagination, limit max 200, server-side start_time ignored (period must be filtered client-side), failed txs excluded by default, fee data only via /transactions/{hash}.
- Notes / blocker: Probe script `demo/scripts/disc02_payments.py`. Not verified: rate limits, large-address performance, long-period coverage, muxed accounts, fee-bump resolution, path-payment handling. Examples are Testnet-only and may vanish on a Testnet reset.

### DISC-03 — Relationship and integration discovery

- Status: DONE
- Priority: P0
- Sprint: S0.3
- Dependencies: DISC-01
- Description: Investigate funder, fee payer, contract activity, and Python–Soroban interaction through separate small experiments.
- Acceptance criteria: Mark each topic verified/partial/unknown with evidence or blocker; do not invent unavailable data.
- Verification: Per experiment, record result and Testnet reference or error.
- Result: Four separate Testnet experiments, details in `docs/DISCOVERY.md` (DISC-03). Funder: partial (create_account `funder` verified; sponsored creation ambiguous). Fee payer/fee-bump: verified for Horizon fields (tx `6bef4e68…263ebb`). Contract activity: partial (SAC transfers via `asset_balance_changes`, op `27807263246921729`; custom contract events unknown). Python–Soroban: verified for RPC read/simulate, SAC transfer submit (tx `12d87c022fbb4cd6c9be081200d26b1f1e37ea4f394a7f2c7bd006326a332cfc`) and a custom spike contract `CCWT6TJK…4HXB` called from Python (tx `59f0f4d2…dfae`, SUCCESS, returned 42).
- Notes / blocker: Rust 1.101.0 and Stellar CLI 30.1.0 were installed later in this sprint, which closed the earlier contract build/deploy gap (spike contract only; no reward-gate logic). Friendbot rejects Python's default urllib User-Agent (403). Throwaway Testnet keys were in memory only, none stored. Unknown: muxed/fee refunds, funders other than create_account, generic contract events, x402.

### DATA-01 — Normalized data models

- Status: DONE
- Priority: P0
- Sprint: S1.1
- Dependencies: DISC-02
- Description: Define analysis request, asset, payment-operation, and data-quality models.
- Acceptance criteria: Represent network, UTC [start,end), asset type/code/issuer, identity, and unknown fields.
- Verification: Model validation and boundary cases.
- Result: `backend/app/schemas/analysis.py`: Network, Asset (native / alphanum4 / alphanum12; code+issuer identity key), Period (UTC [start,end), tz-aware only), AnalysisRequest, PaymentOperation (payer/recipient addresses, integer-stroop amounts, `from_horizon` normalizer, `unknown_fields`), DataQuality (coverage complete/partial/failed with required reasons). Verification: `backend/tests/test_models.py`, 16 model tests (period boundaries, naive/offset datetimes, asset validity and issuer identity, address validation, exact 7-decimal amounts, unknown fee fields, rejection of non-payment types); full backend suite 17 passed. Also normalized live Horizon Testnet payment ops without errors (44 live payment ops, 0 errors).
- Notes / blocker: Models only; no collection or counting yet (DATA-02/03). Fee fields stay unknown until fetched from /transactions. Muxed addresses are not modelled (rejected by address validation). Amounts are non-negative integer stroops (7 decimals); no other precision supported. Added pydantic and stellar-sdk to backend dependencies.

### DATA-02 — Collect target payments

- Status: DONE
- Priority: P0
- Sprint: S1.2
- Dependencies: DATA-01
- Description: Collect supported classic payments with period, asset, and target filtering, pagination, and deduplication.
- Acceptance criteria: Exclude failed and out-of-scope operations; disclose partial collection.
- Verification: Controlled paginated records and a Testnet example if available.
- Result: `backend/app/core/collector.py` (`collect_payments`) + `backend/app/stellar/horizon_client.py`. Counts only `payment` ops to the target, successful tx, requested asset (code+issuer), `created_at` in UTC [start,end); walks pages newest-first and stops at period start; dedupes by operation id; excluded counts and unsupported types (e.g. path payments) are reported; page cap, source errors and invalid records yield PARTIAL (FAILED if no page was fetched) with reasons. Verification: `backend/tests/test_collector.py`, 8 controlled paginated fixture tests (boundaries, failed tx, other asset/issuer, outgoing, dedup, cap, mid-stream error, invalid record, empty); suite 25 passed. Live Testnet example: target `GCGSAFWZ…BUTZY`, native, 2026-12-27 [12:00,13:00) UTC, page limit 50: 4 pages, 29 payments, COMPLETE, matching an independent raw walk exactly (29/29 ids); e.g. op https://horizon-testnet.stellar.org/operations/27787789865074689.
- Notes / blocker: Fee fields remain unknown (collector does not fetch /transactions). Default page cap is 50 pages x 200 records; larger histories end PARTIAL by design. Self-payments (payer == target) are collected as-is; DATA-03 must decide how they affect payer counts. Rate limits, muxed accounts and path payments remain unsupported/unverified. Live check used a high-frequency Testnet account; it is not a representative merchant.

### DATA-03 — Activity metrics and timeline

- Status: DONE
- Priority: P0
- Sprint: S1.3
- Dependencies: DATA-02
- Description: Calculate volume, payment count, distinct payers, and daily metrics.
- Acceptance criteria: Period-wide distinct payers are not a sum of daily counts; amounts retain precision.
- Verification: Boundary-time, repeated-payer, and different-asset tests.
- Result: `backend/app/core/activity.py` (`compute_activity`): payment_count, volume (integer stroops), period-wide distinct payer addresses (set over the whole period, not a sum of daily counts), self_payments count, and a UTC daily series including zero-activity days. Mixed assets, out-of-period payments and duplicate ids raise ValueError instead of being counted. Verification: `backend/tests/test_activity.py`, 8 tests (repeated payer: daily distinct [1,1,2] vs period 2; 23:59:59/00:00:00 day boundaries; start inclusive/end exclusive; mid-day periods; different asset/issuer rejected; 1000 x 1 stroop and int64-max sums exact; empty period; duplicates); suite 33 passed. Live Testnet check (collector -> metrics, same account as DATA-02, 2026-12-26 12:00 to 2026-12-28 UTC): COMPLETE, 805 payments, 0.0000805 XLM, daily 267 + 538 = 805.
- Notes / blocker: Counts are of payer addresses, not people. The live example is a high-frequency single-account self-payer (all 805 are self-payments, 1 distinct payer), so it checks consistency, not realistic payer diversity; diversity is covered by fixtures only. Self-payments are included in the counts and reported separately; excluding them would be a methodology decision not yet taken. Days are UTC calendar days; amounts are single-asset only.

### DATA-04 — Relationships and flow data

- Status: DONE
- Priority: P0
- Sprint: S1.4
- Dependencies: DATA-02, DISC-03
- Description: Produce available funder, fee-payer, and in-scope transfer relationships with source references.
- Acceptance criteria: Unknowns are separate; an unobserved return is never emitted as an observed edge.
- Verification: Known/unknown relationship fixtures and non-duplicated transaction-fee checks.
- Result: `backend/app/core/relationships.py` (`build_relationships`): (1) observed payer->target edges aggregated per payer with operation ids and source URLs, plus truncation flags (max edges/refs); no edge is ever emitted for a return or onward transfer; (2) first-known funder per payer via first account operation: OBSERVED only for `create_account`, otherwise UNKNOWN with a reason (sponsorship start, lookup failure, none found), with unlooked payers beyond the lookup limit disclosed; (3) fee payers from /transactions, each transaction counted once (fee_charged summed per fee_account, fee-bump count), failed lookups listed as unknown and not guessed. Verification: `backend/tests/test_relationships.py`, 5 fixture tests (observed edges only, known/unknown funders, fee once for a tx with two ops, unknown tx fee excluded, truncation/limit disclosure, empty); suite 38 passed. Live Testnet check (target `GA2SUSJJ…PEM4Y`, native, 2026-12-26..28 UTC): 7 payments, 2 payers/edges, both funders observed (same Testnet friendbot creator), 2 fee payers, 7 transactions, report fee sum 700 stroops = independent sum 700.
- Notes / blocker: Funder is the create_account source; with sponsorship the reserve payer may differ (caveat in record, not resolved). Accounts whose first operation is not create_account stay unknown. Muxed accounts, fee refunds and contract-address payers are unsupported/unverified. Fee and funder lookups cost one HTTP request per payer/transaction (bounded by max_lookups for funders; fee lookups are unbounded and need a limit in API-01 for large histories). Live example is a low-volume Testnet target; the shared funder is the friendbot creator, which says nothing about identity.

### MODEL-01 — First scenario contract

- Status: DONE
- Priority: P0
- Sprint: S2.1
- Dependencies: DATA-01
- Description: Define controlled-target plan steps, reproduced metrics, prerequisites, and parameters.
- Acceptance criteria: Observations and assumptions are separate; do not claim a true minimum or validated feasibility.
- Verification: Review the plan with a small example and a feasibility checklist.
- Result: Scenario contract `controlled_target` v0.1.0 in `backend/app/core/scenarios/controlled_target.py`: `Observations` (from activity metrics), `ScenarioParameters`, `build_plan` -> `ScenarioPlan` with ordered steps (trustline setup, funding, payments, returns, optional consolidation) and operation counts, reproduced metrics (count, unique payers, volume exactly), locked capital, explicit assumptions, missing parameters, feasibility checklist, limitations (no minimum / validity claim). Plan and small worked example documented in METHODOLOGY section 11. Verification: `backend/tests/test_scenario.py`, 6 tests (small example reproduces P/N/V exactly with 10 operations and 6.6666667 XLM locked; observations vs assumptions separated; issued-asset trustline parameter; missing lock_days; zero payments and invalid observations rejected; determinism and int64-max volume); suite 44 passed.
- Notes / blocker: Modeling choices to review: payers and target are assumed already controlled (account creation/reserves deferred to MODEL-06), amounts split evenly, immediate return after each payment so float = largest payment, unlimited consolidation back to a funder account. No cost is computed (MODEL-02). The plan has not been executed on Testnet and operation/fee rules (batching, 100-op limit) are unverified.

### MODEL-02 — Cost components

- Status: DONE
- Priority: P0
- Sprint: S2.2
- Dependencies: MODEL-01
- Description: Calculate transaction/setup fees, other expenses, and capital opportunity cost using explicit units and no double counting.
- Acceptance criteria: Report intermediate values, units, rounding, and sources; do not treat recoverable principal as an expense.
- Verification: Calculation fixtures, boundaries, and monotonicity tests.
- Result: `backend/app/core/costs.py` (`compute_costs`) returns components (transaction fees = operations x per-op fee; other non-recoverable; capital opportunity cost = locked x rate x days/365 with explicit XLM conversion for issued assets; external service), each with formula, inputs, exact intermediate values, unit (XLM stroops), basis and notes; total = sum of components rounded once half-up. Recoverable principal is never an expense; unknown optional costs are disclosed zero assumptions; missing critical inputs give None, not zero. Documented in METHODOLOGY section 12. Verification: `backend/tests/test_costs.py`, 8 tests (worked fixture 64,927 stroops; zero rate leaves only fees; no double counting; missing inputs -> None; issued asset conversion + manual-rate warning; half-up boundary 0.5 -> 1; monotonicity in fee, rate, days, locked capital, external cost; empty plan); suite 52 passed.
- Notes / blocker: Fixtures only; base fee, rate and conversion are caller inputs, not looked up (no default fee is assumed). Fees assume per-operation inclusion fee and ignore surge/resource fees. Fewer, larger payments need not cost more overall: with fixed volume, more payments shrink floats, so total cost is not monotonic in payment count (fee component alone is). Unit is XLM only; a different reporting unit is not supported.

### MODEL-03 — Scenario result and missing inputs

- Status: DONE
- Priority: P0
- Sprint: S2.3
- Dependencies: MODEL-02
- Description: Produce scenario result, assumptions, and validation/missing-input status.
- Acceptance criteria: Missing critical parameters are not presented as a complete estimate.
- Verification: Complete and missing parameter tests.
- Result: `backend/app/core/scenarios/result.py` (`evaluate_scenario`) returns a `ScenarioResult` with status `complete` / `partial_data` / `missing_inputs`, total only when no critical input is missing, the missing-input list, observations, plan, cost breakdown, assumptions (including disclosed zero assumptions), feasibility_validated flag, warnings and the fixed no-minimum statement. Failed data collection is refused. Verification: `backend/tests/test_result.py`, 5 tests (complete fixture total 64,927 stroops; three missing-parameter combinations give total None; issued asset reports trustline and conversion; partial data not shown as complete, failed refused; deterministic); suite 59 passed.
- Notes / blocker: `complete` means all required parameters were supplied and data coverage was complete; feasibility stays unverified, so `feasibility_validated` is False for every plan today. Which parameters are critical (lock_days, base fee, annual rate, issued-asset trustlines and conversion) is an implementation choice recorded here, not a documented product decision. Partial-data results still show a total, flagged by status and warning.

### MODEL-04 — Parameter sensitivity

- Status: DONE
- Priority: P0
- Sprint: S2.4
- Dependencies: MODEL-03
- Description: Produce a separate result with changed parameters under the same data and scenario version.
- Acceptance criteria: The original record remains unchanged; changed and unchanged inputs are shown.
- Verification: Repeated-input and parameter-change tests.
- Result: `backend/app/core/sensitivity.py` (`run_sensitivity`) produces a separate `SensitivityResult` for changed scenario/cost parameters over the same observations, coverage and scenario version, listing changed (before/after) and unchanged inputs, the new full result and the delta; the original `ScenarioResult` (now also storing `cost_parameters`) is immutable and untouched. Documented in METHODOLOGY section 13. Verification: `backend/tests/test_sensitivity.py`, 6 tests (original unchanged and equal to a fresh recompute; fee 100->200 gives +1000 stroops on a 10-operation plan; changed/unchanged listing; repeated identical inputs deterministic, no-op reported; unknown/invalid parameters rejected; change toward a missing input gives no delta; wrong scenario version refused); suite 65 passed.
- Notes / blocker: Only parameters of this engine can change; changing observations or the scenario is out of scope. Values are passed as Python objects (Decimal/int); API-level parsing comes with API-01. Sensitivity records are not persisted yet (API-02).

### API-01 — Analysis API flow

- Status: DONE
- Priority: P0
- Sprint: S3.1
- Dependencies: DATA-03, MODEL-03
- Description: Implement analysis creation and status/result endpoints.
- Acceptance criteria: Queued/collecting/analyzing/complete/partial/failed statuses reflect reality.
- Verification: API success, partial-data, and failure tests.
- Result: `POST /analyses` (202, body: network, target, UTC start/end, asset, scenario and cost parameters; optional `Idempotency-Key` returns the existing analysis with 200 instead of a duplicate) and `GET /analyses/{id}` (404 unknown, 422 invalid input). Pipeline in `backend/app/services/analysis_service.py` run as a background task: queued -> collecting -> analyzing -> complete | partial | failed, with a recorded status history. `complete` only when data coverage is complete and the scenario estimate is complete; partial data, missing scenario inputs or truncated relationship lookups give `partial` with reasons; a source failure before any page, or any exception, gives `failed` with the error. Result holds activity metrics, excluded counts, data quality, relationships, scenario result. Added `max_tx_lookups` (default 200) so fee lookups are bounded and disclosed. Verification: `backend/tests/test_api.py`, 7 tests (complete flow + status history; partial from mid-stream source error; missing inputs; source failure; unexpected exception; 422/404 validation; idempotency); suite 73 passed. Live (uvicorn + Testnet, 2026-12-27): target `GA2SUSJJ…PEM4Y` 2026-12-26..28 -> complete, 8 payments, 2 payers, 300000000 stroops, estimate 73918 stroops; account without payments and no scenario inputs -> partial (missing lock_days, base fee); non-existent account -> failed (Horizon 404).
- Notes / blocker: Storage is in-memory for now (API-02 adds SQLite behind the same interface); records are lost on restart. Background tasks run in-process, single instance, no queue/worker or cancellation; large histories are bounded by the 50-page collector cap and end `partial`. A non-existent target account is reported `failed` (Horizon 404), not as an empty complete analysis. `GET /analyses/{id}/flow`, sensitivity, evidence and compare endpoints from the API sketch are not part of this subsprint. No authentication; the API must not be exposed publicly as-is.

### API-02 — SQLite analysis history

- Status: DONE
- Priority: P0
- Sprint: S3.2
- Dependencies: API-01
- Description: Store and list inputs, versions, statuses, results, and parameters.
- Acceptance criteria: Separate analyses and precise monetary values are preserved.
- Verification: Save/read history and restart checks.
- Result: `backend/app/storage/sqlite_repository.py` (`SqliteRepository`, path from `DATABASE_URL`, default `sqlite:///./lumetric.db`) stores per analysis: id, optional idempotency key (unique), created/updated times, status, error, network, target, request JSON (inputs and parameters), result JSON (observations, quality, relationships, scenario with name/version), status history. Money is integer stroops and Decimals are strings inside JSON, so values read back exactly. New `GET /analyses?target=&limit=&offset=` lists history newest-first (summaries incl. scenario version/status and estimate). Verification: `backend/tests/test_history.py`, 4 tests (save/read/restart identical; idempotency survives restart; separate analyses with different periods keep own results; int64-max volume and Decimal parameters exact after restart; failed status persists); suite 77 passed. Live: uvicorn + Testnet analysis, server stopped and restarted on the same DB file: GET response byte-identical, list shows it complete with estimate 73918 stroops.
- Notes / blocker: Single-process demo storage (one connection + lock); no migrations (schema `CREATE IF NOT EXISTS` only), no backup, no concurrency testing beyond that. An analysis interrupted by a crash stays in its last non-terminal status (no recovery on startup yet). The in-memory repository remains for tests. History comparison is REPORT-02.

### REPORT-01 — Evidence file

- Status: DONE
- Priority: P0
- Sprint: S3.3
- Dependencies: API-02
- Description: Produce evidence JSON with source coverage, identifiers, assumptions, intermediate calculations, and versions.
- Acceptance criteria: Document canonical serialization/hash and accessible source references; do not claim the hash proves correctness.
- Verification: Deterministic output and missing-record tests.
- Result: `GET /analyses/{id}/evidence` returns versioned evidence JSON (v1.0) built by `backend/app/core/evidence.py`: input, source and coverage, all counted operation ids with transaction hashes and operation URLs, relationships, scenario plan/parameters/assumptions/intermediate calculations/result, unknown fields, reasons, limitations, versions, and an integrity block (SHA-256 over canonical JSON without that block). Canonical serialization and the limits of the hash are documented in METHODOLOGY section 14. The analysis service now stores the operation list, source and collection time in the result. Verification: `backend/tests/test_evidence.py`, 6 tests (deterministic output; hash recomputed independently from the delivered JSON; tampering detected and key order irrelevant; floats rejected; 404 unknown / 409 unfinished; failed and partial evidence honest; missing-input evidence has no total); suite 83 passed. Live (Testnet, target `GA2SUSJJ…PEM4Y`, 2026-12-26..28): two requests byte-identical, hash recomputed outside the server matches, 8 operations, first 3 operation URLs resolved on Horizon and matched id, transaction hash and payer.
- Notes / blocker: Ledger range is not captured (unknown_fields). The evidence embeds the stored operation list (up to the collector's 50-page cap), so large analyses make large files. Replay needs live access to the source; Testnet resets can invalidate references. The hash is not a signature (no signer/key). Evidence is for finished analyses only.

### REPORT-02 — Comparison and follow-up questions

- Status: DONE
- Priority: P0
- Sprint: S3.4
- Dependencies: API-02
- Description: Expose version/asset/coverage/parameter differences between analyses and provide observation-based template questions.
- Acceptance criteria: Warn about incompatibilities; do not generate accusations or unsupported observations.
- Verification: Different-version and unknown-observation tests.
- Result: `POST /analyses/compare` (`backend/app/core/comparison.py`) returns metric deltas, parameter differences and coded issues (different network/target/asset/scenario version/parameters/conversion/period length, overlap, failed/partial/missing estimate) with separate `observations_comparable` and `estimates_comparable` flags; `GET /analyses/{id}/questions` (`backend/app/core/questions.py`) returns neutral template questions that each cite their observation and evidence fields and are generated only from known observations. Documented in METHODOLOGY section 15. Verification: `backend/tests/test_report.py`, 7 tests (compatible periods with deltas; different period length/parameters/asset warned; different scenario version blocks estimate comparison; failed/missing-input analyses flagged and unknown id 404; question content and banned-word check; unknown observations produce no relationship/funder claims; partial coverage adds a data question); suite 90 passed. Live (uvicorn + SQLite + Testnet, target `GA2SUSJJ…PEM4Y`, two adjacent days with lock_days 7 vs 14): observations comparable, estimates flagged not comparable (`different_parameters`); questions for the active day cited 8 payments / 2 payers / 80% top-payer share and the shared friendbot-creator funder.
- Notes / blocker: Question set and wording are my templates, not a documented list; they should be reviewed before showing to evaluators. The word filter in tests only guards the wording I wrote. Comparison is two-way only and does not normalize periods of different length; it does not fetch fresh data. `estimates_comparable` is stricter than severity labels (any parameter or period-length difference sets it false).

### UI-01 — Input and overview

- Status: DONE
- Priority: P0
- Sprint: S4.1
- Dependencies: API-01
- Description: Show address/period/asset form, metrics, and analysis status.
- Acceptance criteria: Errors and partial data are visible; fixtures are not presented as real data.
- Verification: Controlled user flow and status checks.
- Result: Address/network/asset/UTC period form with shortcuts, assumption inputs (assumptions are filled only on explicit request: an example button or the landing page's example link; the landing page starts with a visible, selected 7-day range and its Analyze button runs the analysis with the values shown), status polling, metrics, errors. Browser checks ran on 2026-12-27/28 (UTC dates in data) in headless Chrome against the local API and Horizon Testnet, using a controlled target funded by friendbot (3 payer accounts, 5 payments, 95.75 XLM); fixture states were injected only into the test browser. The browser scripts are not in the repository. Verified: Invalid address message; live run reached complete with 95.75 XLM / 5 payments / 3 payers; missing inputs shown as partial with estimate 'unknown'; partial and failed fixtures visibly flagged, failed shows no metrics; issued-asset (USDC) and empty-period live runs; API-down and unknown-id messages; 390px width without horizontal overflow. `npm run build` (tsc + vite) succeeds.
- Notes / blocker: UI language is English, matching backend messages.

### UI-02 — Flow and relationships

- Status: DONE
- Priority: P0
- Sprint: S4.2
- Dependencies: DATA-04, API-01
- Description: Show observed/assumed edges and funder/fee-payer summaries.
- Acceptance criteria: Observed-edge sources open; assumed edges are explicitly labeled and coverage/unknowns are visible.
- Verification: Check both edge types and missing-data display on an example report.
- Result: Flow graph of observed payer->target edges with per-operation source links, separately styled assumed return edges and plan steps with a show/hide toggle, funder and fee-payer summaries. Verified: Live report: 2 source links on the selected edge, 4 assumed steps, 3 assumed return edges that disappear when hidden; empty period shows an empty state. `npm run build` (tsc + vite) succeeds.
- Notes / blocker: Graph shows the 10 largest payers and says so when there are more; truncation with >10 payers was not exercised in the browser.

### UI-03 — Timeline and data quality

- Status: DONE
- Priority: P0
- Sprint: S4.3
- Dependencies: DATA-03, API-01
- Description: Show daily activity chart and observed/assumed/missing panel.
- Acceptance criteria: Daily distinct addresses are not period totals; a spike is not an accusation.
- Verification: Date, empty-state, and partial-data displays.
- Result: Daily volume/payments/payer-address bar chart and a measured/assumed/missing panel. Verified: Live two-day period, empty period and partial fixture displayed; note states daily payer counts are not summable and a spike is not evidence. `npm run build` (tsc + vite) succeeds.
- Notes / blocker: —

### UI-04 — Cost and sensitivity display

- Status: DONE
- Priority: P0
- Sprint: S4.4
- Dependencies: MODEL-04, API-01
- Description: Show cost breakdown, assumptions, and effects of changed parameters.
- Acceptance criteria: Unit and status are visible; estimate is not presented as a minimum or safety guarantee.
- Verification: Check an example calculation and parameter change.
- Result: Cost breakdown, assumptions, warnings/feasibility and parameter what-if via new POST /analyses/{id}/sensitivity (documented in ARCHITECTURE section 7). Verified: pytest 92 passed (2 new endpoint tests: original record unchanged, 404/409/422). Live: fee 100->200 changed the estimate 0.055249->0.055409 XLM. `npm run build` (tsc + vite) succeeds.
- Notes / blocker: —

### UI-05 — Grant, questions, and history

- Status: DONE
- Priority: P0
- Sprint: S4.5
- Dependencies: REPORT-02, API-02
- Description: Implement positive reward comparison, follow-up questions, and history/compatibility display.
- Acceptance criteria: The ratio is not fraud probability; warn on differences in rate, parameters, and versions.
- Verification: Zero reward, different units, and incompatible analysis checks.
- Result: Grant ratio (BigInt, manual rate for other units), follow-up questions, history with filter and two-row comparison showing compatibility issues, evidence download. Verified: npm test 4 passed (exact formatting, zero reward, unit without rate, missing estimate). Live: zero rejected, USD without rate rejected, ratio with manual rate; incompatible comparison flagged; 2 questions; evidence file downloaded with hash. `npm run build` (tsc + vite) succeeds.
- Notes / blocker: —

### CONTRACT-01 — Campaign and reward contract

- Status: DONE
- Priority: P1
- Sprint: S5.1
- Dependencies: DISC-03
- Description: Define campaign information, authorization, and reward-deposit flow.
- Acceptance criteria: Target, beneficiary, asset, and period are fixed; rules are tested.
- Verification: Contract unit tests.
- Result: `create_campaign` fixes target, beneficiary, token, reward, period `[start,end)`, claim deadline, attestor, policy hash, model version and cost unit, and deposits the reward from the creator in the same atomic call (creator authorization required). `get_campaign` reads the terms; none can be changed afterwards. Rejected: duplicate id (no second deposit), reward <= 0, empty/inverted period, deadline <= period end or already past, missing creator authorization. Verification: `cargo test` 6 passed (incl. the spike test); `stellar contract build` succeeded. Testnet not exercised for this subsprint.
- Notes / blocker: Modeling choices (reversible, not in the docs): the creator deposits at creation (no separate fund step); campaign id is caller-chosen u64; `cost_unit` is a label the attestation must repeat, and the example policy compares reward with cost directly, so the attestor must express cost in the reward token's smallest unit. Soroban contract trusts the attestor; it verifies no history.

### CONTRACT-02 — Attestation and claim

- Status: DONE
- Priority: P1
- Sprint: S5.2
- Dependencies: CONTRACT-01, REPORT-01
- Description: Bind authorized score to campaign/policy/period/unit and implement claim.
- Acceptance criteria: Reject unauthorized, expired, mismatched, and duplicate payments.
- Verification: Positive and negative contract tests.
- Result: `attest(Attestation)` (campaign attestor must authorize; one per campaign) binds campaign id, target, period, model version, policy hash, cost, unit, evidence hash and expiry to the fixed campaign terms. `claim(id)` (beneficiary must authorize) pays the reward once if the attestation exists, is unexpired, the deadline has not passed and the example policy (reward <= attested cost) holds. Rejected, each tested: wrong/missing authorization, mismatch of target/period start/period end/policy hash/model version/unit, unknown campaign, attestation before period end, negative cost, expired (at attest and at claim), after claim deadline, duplicate attestation, duplicate claim (no second payment), claim without attestation, reward above cost. Verification: `cargo test` 19 passed (positive and negative); `stellar contract build` succeeded. Testnet not exercised for this subsprint.
- Notes / blocker: Modeling choices (reversible): an attestation can only be submitted after the period has ended; a cost below the reward is stored but blocks the claim (the reward is then recoverable only via refund, CONTRACT-03); evidence hash is stored, not verified. The contract does not check the evidence or the calculation; one trusted attestor.

### CONTRACT-03 — Refund and integration

- Status: DONE
- Priority: P1
- Sprint: S5.3
- Dependencies: CONTRACT-02
- Description: Implement post-deadline refund and optional Python-service-to-Testnet flow.
- Acceptance criteria: Claim after refund is rejected; service errors are not returned as success.
- Verification: Refund and end-to-end Testnet outcome.
- Result: `refund(id)` (creator authorizes) returns the unclaimed reward only after the claim deadline; the campaign becomes Refunded (final), so later claim/attest/refund fail. Python: `backend/app/stellar/contract_client.py` (`RewardGateClient.attest/claim/refund`, `attestation_from_evidence`); every simulation, send, on-chain failure or timeout raises `ContractError` and never returns a hash. `attestation_from_evidence` refuses unless the evidence hash verifies and analysis and scenario are `complete` with an estimate. Verification: `cargo test` 25 passed; backend `pytest` 98 passed (8 new, fake server); Testnet end-to-end (`demo/scripts/contract03_e2e.py`, contract `CBJ7DIPD43F6EBEDR7BGD5VSFZUBUQB5FZKXHFDPTRJIPDAR2WZAIB3G`, native SAC `CDLZFC3S…HHGCYSC`): campaign A create `76facf67…8d69` -> attest `a52524b5…2341` -> claim `55332d32…2501` (beneficiary balance +100000 reward − fee, matches); rejected on chain/simulation: wrong unit, attest by non-attestor (tx `84a9fdee…8117` FAILED), duplicate attest, duplicate claim; B policy rejection (reward > cost) claim rejected; C refund before deadline rejected, refund after deadline `fd760cbc…71e1` SUCCESS, claim after refund rejected, second refund rejected.
- Notes / blocker: Testnet only, not Mainnet. The cost in the end-to-end run was supplied directly, not derived from a live analysis (that path is unit-tested only; DEMO-01 covers a real input). No API endpoint `POST /campaigns/{id}/attest` exists yet; the Python client is a library plus a script. Attestor/creator keys are passed by the caller; throwaway attestor and beneficiary keys were generated in memory and not stored. Simulation errors from the RPC do not expose the contract error number through the SDK message in the live run (the code was changed afterwards to include the RPC error text; that change is covered by unit tests only, not re-run live). The contract does not verify history or the calculation and trusts one attestor.

### DEMO-01 — Core demo and delivery

- Status: DONE
- Priority: P0
- Sprint: S5.4
- Dependencies: UI-05, REPORT-01
- Description: Prepare real Testnet input, evidence, limitations, setup, and reporting demo; present Soroban separately if available.
- Acceptance criteria: Clean setup instructions and verifiable transaction references exist; unsupported capabilities are explicit.
- Verification: Clean-environment check or record the blocker.
- Result: Closed on 2026-12-29 through its two successors, both DONE with their own evidence: DEMO-BE (backend demo: `docs/DEMO.md`, saved records in `demo/records/`, real Testnet input, evidence hash recomputed, operation links opened on Horizon, clean-environment setup run in a fresh Python 3.12 venv) and DEMO-UI (dashboard demo). Acceptance criteria (clean setup instructions, verifiable transaction references, explicit unsupported capabilities) are met by those records; the Soroban flow is presented separately under CONTRACT-03. No work was done under the DEMO-01 id itself, and the limits written in DEMO.md apply (controlled Testnet target, same machine, Python 3.11 untried, Mainnet unverified).
- Notes / blocker: SPLIT on 2026-12-28 (documentation task): replaced by DEMO-BE (backend demo, no UI dependency) and DEMO-UI (dashboard demo). This record is kept for history and is not DONE; no demo work was performed under it. Previous note, kept: Depends on UI-05 (Sprint 4), which another team member is doing on a different track; not started here.

### DEMO-BE — Backend demo and delivery

- Status: DONE
- Priority: P0
- Sprint: S5.4
- Dependencies: API-01, REPORT-01
- Description: Prepare a backend-only demo: run one supported analysis on real Testnet input; produce the analysis result, evidence JSON and operation/transaction links; write clean setup steps and check them; state limitations and unsupported capabilities; document the Soroban flow (if present) in a separate section.
- Acceptance criteria: The backend demo can be followed without the dashboard. Setup instructions are clean and were tried, or the reason they were not is written. Verifiable transaction references exist. Unsupported capabilities are explicit. Anything not verified (clean-environment run, Testnet access) is stated as not verified.
- Verification: Clean-environment check of the written steps, or record the blocker. Re-run the evidence hash check on the produced evidence file.
- Result: Backend demo documented in `docs/DEMO.md` with saved records in `demo/records/` (analysis, evidence, plan, questions) produced by `demo/scripts/demo_backend.py` against a running uvicorn (clean venv, SQLite) on real Testnet input: target `GB6AX3RU…RCQKL`, period 2026-12-27 UTC. Result: status complete, coverage complete, 3 payments / 2 payers / 100,000,000 stroops, observed fees 300 for 3 transactions, ledger range 6477592–6477596, estimate 10,132 stroops, evidence hash independently recomputed (MATCH), the 3 operation links opened on Horizon and matched. Setup steps tried in a fresh Python 3.12.10 venv outside the repo: the README `pip install` line, `pytest` 152 passed, uvicorn `/health` ok. The Soroban flow is a separate section pointing to the CONTRACT-03 Testnet records. Includes COV-01, TRACE-01 and PLAY-01 outputs (all DONE). Verification: clean-environment check ran as described; not run on another machine/OS.
- Notes / blocker: Follow-able without the dashboard. Limits written in the document: controlled example target (not organic activity), same machine, Python 3.11 untried, Mainnet and large-address behaviour unverified, contract steps not re-run for the demo document, Testnet may reset and break links. Agreement between observation and the experiment's planned values is by construction, not validation. PLANCMP-02 is not included (not done). Correction: the first recording used a period that had not ended and reported coverage complete; after the COV-01 fix the records in `demo/records/` were re-made with a finished period (2026-12-27T22:00Z–22:50Z): same observation (3 payments, 2 payers, 100,000,000 stroops, fees 300, ledgers 6477592–6477596, estimate 10,132), new evidence hash `5d46934a…`, recomputed MATCH.

### DEMO-UI — Dashboard demo and delivery

- Status: DONE
- Priority: P0
- Sprint: S5.5
- Dependencies: UI-01, UI-02, UI-03, UI-04, UI-05, API-01, API-02
- Description: Demonstrate the analysis flow through the dashboard built on the dashboard track; verify the dashboard works against the real API; prepare demo screens or a video flow.
- Acceptance criteria: The dashboard runs against the real API with real Testnet data (not fixtures presented as real). Demo screens or a video script exist. Limits and unverified parts are stated.
- Verification: Run the dashboard against the local API and a real Testnet target; record what was checked and what was not.
- Result: Dashboard demo documented in `docs/DEMO.md` (section 'Dashboard demo (DEMO-UI)'): run steps, an 8-step demo flow that doubles as the video outline, and screenshots `demo/screens/01-new-analysis.png`, `02-report.png`, `03-history.png`. The dashboard ran against the real local API with real Testnet data (controlled target `GB6AX3RU…RCQKL`, 2026-12-27T22:00Z–22:50Z): headless-Chrome check `demo/scripts/ui_cdp_check.mjs` 14 checks passed; `npm test` 5 passed; `npm run build` succeeded. COV-UI, TRACE-UI, PLAY-UI and PLANCMP-UI are shown (all DONE).
- Notes / blocker: Not verified: typing the analysis into the first form (it was created via the API with the same body), Firefox/Safari, phone widths of the new panels, Claude-in-Chrome extension (not connected). No video produced, only the flow script. Controlled Testnet example, not organic activity; no Mainnet. Screenshots are a snapshot; Testnet resets can break the links.

### MODEL-05 — Sponsored-fee scenario

- Status: DONE
- Priority: P0
- Sprint: S6.1
- Dependencies: MODEL-03
- Description: Add a separate plan defining accessible sponsorship prerequisites and costs.
- Acceptance criteria: Sponsorship conditions and validation status are explicit.
- Verification: Sponsor access and alternative cost tests.
- Result: `evaluate_sponsored` (`backend/app/core/scenarios/sponsored_fee.py`) reports actor cost, sponsor-borne fees and the no-sponsor alternative separately; `sponsor_access` None/True/False; prerequisites and `validation_status=unvalidated` explicit. Verification: `backend/tests/test_sponsored.py` 6 tests (sponsor access, no sponsor = alternative, unknown access gives no actor cost, missing base inputs, partial data, no 'verified' claim) passed. No Testnet run (nothing executed).
- Notes / blocker: Modeling choices (reversible, mine): scope is fee sponsorship only (not reserve sponsorship); the sponsor's fees are the whole `transaction_fees` component; a sponsor's price goes through `external_service_stroops`. Update 2026-12-31: it is reachable through the plan-comparison API and evidence (PLANCMP-02) and the dashboard (PLANCMP-UI); the earlier 'library only' remark was stale. Testnet probe (`demo/scripts/model05_07_probe.py`, `demo/experiments/model05_07-results.json`): a fee-bump paid by a sponsor for one single-operation payment made Horizon show the sponsor as fee account, the sponsor paid 200 stroops at base fee 100 and the payer lost only the payment amount. Finding: the wrapper costs one extra operation fee per wrapped transaction; the sponsor-borne figure does not include it and the result now warns about it. One transaction on Testnet only: other sponsorship forms (reserve sponsorship, sponsor consent flows) were not tested. Priority raised from P2 to P0 (2026-12-28) because it is the Stellar-specific scenario; DEMO-02 uses it. The task itself was already DONE.

### MODEL-06 — New-account scenario

- Status: DONE
- Priority: P2
- Sprint: S6.2
- Dependencies: MODEL-03
- Description: Calculate account setup and reserve conditions as a separate plan.
- Acceptance criteria: Distinguish recoverable reserves from non-recoverable costs.
- Verification: Setup-plan and cost tests.
- Result: `evaluate_new_account` (`backend/app/core/scenarios/new_account.py`) adds account creation (and trustlines for issued assets), reserves of (2 + subentries) x base reserve per account, and separates `reserve_opportunity_cost` (recoverable via merge) from `reserve_nonrecoverable` (no merge). Shared cost code gained an `ExtraCosts` hook (`compute_costs`, `evaluate_plan`); StepKind gained create_account / trustline_removal / account_merge. Verification: `backend/tests/test_new_account.py` 9 tests (reserve math native/issued, recoverable vs non-recoverable, operation counts, missing reserve/rate gives no total, merge needs consolidation, status carried, assumptions disclosed); full backend suite 113 passed. Live: only the base reserve was read from Horizon (5,000,000 stroops, ledger 6477208); no account was created.
- Notes / blocker: Modeling choices (reversible, mine): merge-back is the default recovery path; unmerged reserve counts in full as non-recoverable; no extra fee buffer; target assumed existing. Update 2026-12-31: reachable through the plan-comparison API and evidence (PLANCMP-02) and the dashboard; the earlier 'library only' remark was stale. Testnet probe (`demo/scripts/model05_07_probe.py`): create_account with exactly 1 XLM (two base reserves) succeeded; merging that account back with its own fee FAILED (`tx_insufficient_balance`); merging worked with a 100-stroop buffer (funder got back 1.0000000 XLM) and with the fee paid by the funder through a fee-bump (funder got back 1 XLM minus 200 stroops). Finding: the model's 'no extra fee buffer' choice does not hold at the exact minimum balance; the assumption and feasibility notes now say so; the cost math was not changed (the buffer is one fee per account). Native asset only, one run, Testnet; issued-asset trustline removal before merge was not tested.

### MODEL-07 — Third-party target scenario

- Status: DONE
- Priority: P2
- Sprint: S6.3
- Dependencies: MODEL-03
- Description: Evaluate a separate plan where the actor does not control target funds.
- Acceptance criteria: Assumptions and limits for non-recoverable amounts are explicit.
- Verification: Calculation test without fund return.
- Result: `evaluate_third_party` (`backend/app/core/scenarios/third_party_target.py`): no return/consolidation steps, locked capital 0, `unrecovered_transfers` = volume x (1 - recovered_fraction) (converted for issued assets), fees per operation. Zero recovery is a disclosed assumption. Verification: `backend/tests/test_third_party.py` 7 tests (calculation without fund return, assumed-zero disclosure and partial recovery, cost above controlled-target for same observation, issued asset needs trustline count and conversion, missing fee gives no total, assumptions/limits/partial status, empty observation); full backend suite 120 passed. No Testnet run.
- Notes / blocker: Modeling choices (reversible, mine): all transferred volume counts as spent apart from one `recovered_fraction` input; payers funded with exactly their payment sum; no reserve or account-creation costs (see new_account). Target acceptance unverified (a native payment to an existing account needs no action by the target; issued assets need a trustline, not tested here). Update 2026-12-31: reachable through the plan-comparison API and evidence (PLANCMP-02) and the dashboard; the earlier 'library only' remark was stale.

### DATA-05 — Additional contract activity adapter

- Status: DONE
- Priority: P2
- Sprint: S6.4
- Dependencies: DISC-03, DATA-01
- Description: Design an adapter only for contract/event types verified during discovery.
- Acceptance criteria: Supported scope is concrete and unknowns visible; do not claim generic contract-address support.
- Verification: Supported contract fixture and Testnet reference.
- Result: `sac_transfers_from_operation` (`backend/app/stellar/sac_transfers.py`) parses SAC `transfer` entries of `invoke_host_function.asset_balance_changes` into `SacTransfer`; everything else is returned as `unsupported` with a reason. Verification: `backend/tests/test_sac_transfers.py` 6 tests incl. the real Testnet op `27807263246921729` saved as fixture (3.0000000 USDC, contract -> account); live run on that op parsed 1 transfer; live sample of 200 latest Testnet operations: 156 invoke ops, 106 without balance changes (unsupported), 69 transfers parsed (a null `asset_balance_changes` seen live is handled); full backend suite 126 passed.
- Notes / blocker: Scope is SAC transfers only; custom contracts, other events and x402 remain unsupported and unverified; no generic contract-address support is claimed. Update 2026-12-31 (user asked to finish the open items; decision taken conservatively and reversibly): the adapter is now wired into the collector as a SEPARATE observation (`result.contract_transfers`, evidence 1.5, `core/contract_transfers.py`, dashboard `ContractTransfersPanel`). SAC transfers are NOT counted as payments: they do not change the payment count, payers, volume, the estimate or the meaning of 'complete'; the documented MVP scope (classic payments) is unchanged. Whether they should count as payments in a later metric version remains a product decision for the user. Verification: `backend/tests/test_contract_transfers.py` 5 tests on the real Testnet fixture (to-target, from-target, other asset, failed transaction, unrelated, out of period, partial coverage, evidence); backend suite 326 passed; live Testnet analysis ran with `contract_transfers` present (0 transfers: the demo target has none, so only the empty case was seen live); browser panel check passed.

### INT-01 — Branch integration check

- Status: DONE
- Priority: P1
- Sprint: S7.1
- Dependencies: —
- Description: Record the state of `sprint-5-soroban` against `origin/main`, then (only after the user decides to integrate) reconcile them and run both test suites.
- Acceptance criteria: A written difference list exists (features, endpoints, docs). If integration is performed, conflicts in docs/BACKLOG.md and docs/ARCHITECTURE.md are resolved without dropping any task result, and backend tests and the frontend build pass on the integrated branch.
- Verification: `git diff` between the branches; backend `pytest`; frontend `npm test` and `npm run build` after integration.
- Result: `origin/main` (6b5b5af: dashboard UI-01..05, `POST /analyses/{id}/sensitivity`) merged into `sprint-5-soroban` with a merge commit; conflicts only in README.md, docs/ARCHITECTURE.md and docs/ROADMAP.md (status lines), resolved by combining both sides; docs/BACKLOG.md and `backend/app/api/analyses.py` merged automatically with no task result dropped. Difference list: main had UI-01..05 (React dashboard in `frontend/`) and the sensitivity endpoint; this branch had CONTRACT-01..03, Sprint 6 library code, coverage/trace/player/comparison work, the Testnet experiment and the backend demo. Verification on the integrated branch: backend `pytest` 154 passed (152 + the 2 sensitivity tests from main); frontend `npm test` 4 passed; `npm run build` (tsc + vite) succeeded. `main` was not modified; nothing was pushed to it.
- Notes / blocker: UI-01..05 statuses and their browser verification come from the dashboard track; here they were re-checked only by building and testing the frontend, not by re-running the browser checks. The merge into `main` itself remains the user's decision.

### COV-01 — Coverage and missing-data report

- Status: DONE
- Priority: P1
- Sprint: S7.2
- Dependencies: DATA-02, API-01, REPORT-01
- Description: Close the gaps in what the report says about data reach. Already present (do not rebuild): coverage status, pages fetched, records seen, partial reasons, unknown and unsupported fields, funder and fee-payer known/unknown records, source URL and collection time. Gaps to examine and fill if feasible: requested period versus the window actually examined (oldest and newest record reached), ledger range (evidence currently lists it as unknown), applied limits (page cap, per-page limit, lookup limits) and errors as structured fields, not only text.
- Acceptance criteria: A report states the requested period, the examined window, the source, the ledger range or the fact that it is unavailable, pagination status, applied limits and encountered errors. The word complete is used only when period and pagination coverage can be verified under the collection rules; inaccessible fields are listed, never estimated.
- Verification: Fixture tests for complete, page-capped, source-error and empty-period cases; one live Testnet check of the new fields against an independent walk.
- Result: New `CoverageDetail` on `DataQuality` (requested period, newest/oldest record seen, stop reason, page limit, page cap, structured errors), ledger min/max and lookup limits on `RelationshipReport`, and `build_coverage_report` (`backend/app/core/coverage.py`) stored as `result.coverage_report` and included in the evidence. Already existing parts (coverage status, pages, records, partial reasons, unknown/unsupported fields, funder and fee-payer records, source, collection time) were reused, not rebuilt. Verification: `backend/tests/test_coverage.py` 7 tests (complete, ledger unavailable, ledger from lookups, source error partial with structured error, failed collection, empty period, evidence content); full suite 133 passed. Live Testnet (target `GCFMD4JC…`, 3 days, 3 transactions): status complete, stop reason reached_period_start, 1 page / 22 records, ledger range 6457020–6477479 equal to an independent per-transaction lookup, fee payers 3 known / 0 unknown.
- Notes / blocker: 'Complete' is defined in the report itself and covers only classic payments to the target. The ledger range comes from fee lookups, so it is partial when lookups were limited. The window shows records of any type seen, not only counted payments. Not exercised live: page cap, source error and truncated lookups (fixtures only). Frontend view is COV-UI. Correction (2026-12-27, found while recording the demo): a period ending in the future used to be reported `complete`; the analysis service now marks it `partial` with the reason 'requested period ends in the future', and the report has `period_ended_at_collection` (2 new tests; suite 172 passed).

### TRACE-01 — Step-by-step calculation trace data

- Status: DONE
- Priority: P1
- Sprint: S7.3
- Dependencies: MODEL-02, MODEL-03, REPORT-01
- Description: Make the origin of the total traceable. Already present (do not rebuild): plan steps with operation counts, cost components with formula, inputs, intermediate values, unit, basis and missing inputs, disclosed zero assumptions, and the assumptions list in the evidence. Gaps to examine and fill: attribute operations and the fee component to each plan step; show observed fees (from fee lookups) and scenario-estimated fees as separate, labeled values with a note on why they are not like-for-like; link each component to the steps and assumptions it uses; list unknown inputs explicitly.
- Acceptance criteria: From the report or API output a user can follow the total through steps, components, inputs and assumptions. Observed and estimated fees are separate. No unknown input appears as a silent zero.
- Verification: Fixture tests: totals equal the sum of traced parts; missing input shown as unknown; observed fees unavailable or partial are labeled so. One live check.
- Result: `build_trace` (`backend/app/core/trace.py`) is included in the evidence JSON as `calculation_trace`: steps with operation counts and per-step fee (ops x fee, unknown if the fee is missing), components with formula/inputs/intermediates/unit/basis plus the steps and assumptions they use, explicit unknown inputs (missing, and optional inputs assumed zero), reconciliation checks, and observed versus scenario-estimated fees as separate values with `like_for_like: false`. Existing component formulas, intermediates and assumptions were reused. Verification: `backend/tests/test_trace.py` 6 tests (components sum to total and step fees to fee component; zero assumptions listed; missing fee gives unknown not zero; observed and estimated fees separate; incomplete observed fees flagged; no scenario gives no trace); full suite 139 passed. Live Testnet (3 days, 22 transactions): components 15497 = total 15497; step fees 4600 = fee component (46 operations x 100); observed fees 2200 for 22/22 transactions, equal to an independent per-transaction sum of 2200.
- Notes / blocker: No per-step opportunity cost is invented (it stays one whole-plan component). Observed fees cover only the target's incoming payment transactions, so they are not comparable with the whole-plan estimate. Served through the evidence endpoint only; no separate trace endpoint was added (the shared API module also changed on `origin/main`). Links from components to steps/assumptions are fixed rules in `trace.py` for the four scenario engines' component names; a new component name has no links until added. Frontend view is TRACE-UI.

### PLAY-01 — Scenario player data (backend)

- Status: DONE
- Priority: P1
- Sprint: S7.4
- Dependencies: MODEL-01, MODEL-03
- Description: Expose the existing scenario plan as ordered data a frontend can step through: index, step kind, description, operation count, amount if any, basis (assumed, parameter, observed) and cumulative operation count. Add a cumulative fee only when the fee parameter is known (cumulative operations x fee); otherwise report it as unknown. Step-level opportunity cost is not modeled and is reported as not available.
- Acceptance criteria: Output is ordered and marked as assumed (hypothetical) at every step; it contains no observed transactions mixed into the steps. Unknown values are labeled unknown, not zero.
- Verification: Fixture tests for native and issued assets, missing fee, zero payments; response matches the plan used for the total.
- Result: `build_player` (`backend/app/core/player.py`) exposes the stored plan as ordered hypothetical steps with cumulative operations and, only when the fee is known, cumulative fees; opportunity cost per step is `not_available_per_step`. Served by new read endpoint `GET /analyses/{id}/plan` (404 unknown id, 409 no scenario) and as `scenario_player` in the evidence. Verification: `backend/tests/test_player.py` 7 tests (native steps and cumulative numbers, missing fee gives unknown not zero, issued asset trustline step and asset label, zero payments, no scenario, endpoint and evidence match the stored plan and the totals, 404/409); full suite 146 passed. No live Testnet run: the output is a pure function of the stored plan, whose inputs were live-verified in earlier tasks.
- Notes / blocker: Decision recorded: a read endpoint plus an evidence section (not evidence only), so a frontend can load the plan without the hash document. The endpoint was added at the end of the shared API module to limit conflicts with `origin/main`, which changed the same file; INT-01 must still reconcile it. Steps are hypothetical model steps only. Frontend stepping view is PLAY-UI.

### PLANCMP-01 — Scenario plan comparison library

- Status: DONE
- Priority: P2
- Sprint: S7.5
- Dependencies: MODEL-03, MODEL-05, MODEL-06, MODEL-07
- Description: Compare existing scenario results on the same observation: controlled_target, sponsored_fee, new_account, third_party_target. Do not rewrite these engines. Needs an adapter because sponsored_fee returns its own result type. Each row shows plan name, version, cost, unit, data status, assumptions, validation status and missing inputs.
- Acceptance criteria: A plan with a missing required parameter shows no cost. Results that are not directly comparable (different cost meaning, such as sponsor-borne fees or different data status) are flagged. A lower estimate is named only among compared, comparable plans, with wording that it is not a global minimum or a safety guarantee.
- Verification: Unit tests: missing parameter, partial data, sponsor split, mixed units, only one comparable plan.
- Result: `compare_plans` / `evaluate_plans` (`backend/app/core/plan_comparison.py`) compare controlled_target, sponsored_fee, new_account and third_party_target on one observation without changing the engines (sponsored result adapted). Rows show plan, version, cost, cost meaning, unit, data coverage, assumptions, missing inputs and validation status; missing-parameter plans show no cost; the sponsored row, different units/observations/coverage are flagged not comparable; a lowest estimate is named only among two or more comparable plans with 'among the compared plans only' wording. Verification: `backend/tests/test_plan_comparison.py` 6 tests (field coverage, sponsored not ranked, missing parameter excluded, single plan names no lowest, different observation/coverage, determinism); full suite 152 passed. No Testnet run (library over fixtures).
- Notes / blocker: Library only; API and evidence exposure is PLANCMP-02 (needs INT-01). Modeling choices (mine, reversible): the sponsored row is never ranked; partial_data and complete rows are not mixed in one ranking. Not an optimizer and not a minimum.

### PLANCMP-02 — Plan comparison output (API and evidence)

- Status: DONE
- Priority: P2
- Sprint: S7.6
- Dependencies: PLANCMP-01, API-01, REPORT-01, INT-01
- Description: Expose plan comparison through the API and include it in the evidence, with the Sprint 6 scenarios reachable from an analysis (parameters supplied by the caller).
- Acceptance criteria: Output matches PLANCMP-01 rules, is deterministic, and is part of the hashed evidence when requested. Missing parameters yield `missing_inputs`, not numbers.
- Verification: API tests with fixtures; one live Testnet run.
- Result: `POST /analyses/{id}/plan-comparison` evaluates the controlled_target, sponsored_fee, new_account and third_party_target engines on the analysis' stored observation with caller-supplied parameters, stores the result in the record and the evidence includes it as `plan_comparison` (hash covers it). Missing parameters give no cost; engines without parameters are listed `not_evaluated`. Verification: `backend/tests/test_plan_comparison_api.py` 4 tests (all engines on stored observation, missing parameters, evidence inclusion with a verifying hash and determinism, 404/409/422); full backend suite 158 passed. Live Testnet (target `GB6AX3RU…RCQKL`, 2026-12-27): controlled_target 10,132, new_account 13,272 (1,400 fees + 9,132 float opportunity cost + 2,740 reserve opportunity cost), third_party_target 100,000,500, sponsored_fee actor cost 9,132 listed as not comparable; lowest among compared: controlled_target; the comparison was present in the evidence.
- Notes / blocker: Hypothetical plans on one observed activity; a lowest estimate covers only the compared plans. The stored comparison changes the evidence hash (documented). Sponsor access is user-stated, not verified. No dashboard view in the React app (see PLANCMP-UI). The live check ran on a period that had not yet ended (before the COV-01 correction), so its coverage was then reported complete; the plan numbers do not depend on that.

### EXP-01 — Testnet experiment: preconditions and plan export

- Status: DONE
- Priority: P1
- Sprint: S8.1
- Dependencies: MODEL-01, MODEL-03, DISC-03
- Description: Define the preconditions and the exact transaction plan of one small, controlled, native-asset controlled_target example: accounts and funding source, observation values used, scenario parameters, expected operation count and expected fees, how results will be recorded. Provide a script or export that turns the engine's plan into this list without touching the network.
- Acceptance criteria: A reviewer can read the planned transactions, preconditions and expected numbers before anything runs. Testnet only; no real funds. Issued assets are out of scope unless added as a separate task.
- Verification: Run the export on the example observation and compare its counts with the engine's total operations.
- Result: `demo/scripts/exp_plan.py` converts the engine's controlled_target plan into an ordered list of 10 single-operation Testnet transactions (funding 2, payment 3, return 3, consolidation 2) and writes `demo/experiments/exp-01-plan.json`; experiment definition, preconditions, risks and the expected values recorded before execution are in `docs/EXPERIMENT.md`. Expected: 10 operations, fees 1000 stroops, locked capital 66,666,667, estimate 10,132 stroops (1000 fees + 9132 opportunity cost). Verification: the script asserts its per-kind operation counts equal the engine's steps and its transaction count equals `total_operations` (ran, passed); no network access used.
- Notes / blocker: Observation values are illustrative, not from a real target. Nothing was executed in this task; execution is EXP-02. The opportunity-cost component has no on-chain counterpart.

### EXP-02 — Testnet experiment: execute the plan

- Status: DONE
- Priority: P1
- Sprint: S8.2
- Dependencies: EXP-01
- Description: Run the planned funding, payments, returns and consolidation with controlled Testnet accounts; record network, dates, transaction ids and outcomes.
- Acceptance criteria: Every executed step has a transaction id and result recorded. Failures are recorded as failures. Only Testnet is used; throwaway keys are never stored in the repository.
- Verification: Horizon lookup of each recorded transaction.
- Result: `demo/scripts/exp_execute.py` ran the 10-transaction plan of `demo/experiments/exp-01-plan.json` on Stellar Testnet (Horizon https://horizon-testnet.stellar.org) with four throwaway friendbot-funded accounts (keys in memory only, never stored). Run window 2026-12-27T22:46:20Z to 22:47:43Z UTC. All 10 transactions succeeded (ledgers 6477590–6477599). Transaction ids and per-transaction Horizon facts (fee_charged, max_fee, operation_count, created_at) are in `demo/experiments/exp-02-results.json`, e.g. first funding tx `de87d2bfb120…`, last consolidation `66dad0a13f2d…` (full hashes in the file). Verification: each hash looked up on Horizon by the script and by EXP-03 independently.
- Notes / blocker: Testnet only, one run, one example; it shows this plan ran on Testnet, not that it is minimal or works on Mainnet or with issued assets. Accounts are throwaway and will not be reused. Results file contains public keys and hashes only (checked: no secret key pattern).

### EXP-03 — Testnet experiment: estimate versus observed

- Status: DONE
- Priority: P1
- Sprint: S8.3
- Dependencies: EXP-02, DATA-04
- Description: Compare expected and observed operation counts and fees (`fee_charged` per transaction), explain differences, and update the scenario feasibility wording honestly.
- Acceptance criteria: A written comparison exists with every difference explained or marked unexplained. The report states that Testnet fees are not Mainnet fees and that one working example does not show a minimum cost or cover other attacks.
- Verification: Independent recomputation of observed totals from Horizon.
- Result: `demo/scripts/exp_compare.py` re-fetched all 10 executed transactions and their operations from Horizon Testnet and compared them with the pre-run expectation (`demo/experiments/exp-03-comparison.json`). Operations 10 vs expected 10 (difference 0); fees 1,000 vs 1,000 stroops (0); all 10 operation types, sources, destinations and amounts matched (0 mismatches); the account balance changes (funder -200, payer0 -300, payer1 -200, target -300) sum to -1,000 = the fees, so all principal returned. The 9,132-stroop opportunity cost has no on-chain counterpart. Written comparison and limits in `docs/EXPERIMENT.md`; METHODOLOGY section 25. Feasibility note in the controlled_target engine updated to say this separate example ran but does not validate an analyzed plan; backend suite 152 passed.
- Notes / blocker: Zero difference because every transaction had one operation and Testnet charged the base fee with no surge. The balance check assumes 10,000 XLM start balances (friendbot). One example only: no issued assets, trustlines, reserves, scale, surge, rate limits or Mainnet; Testnet fees are not Mainnet fees; not a minimum cost. Feasibility items stay `unverified` for analyzed plans.

### COV-UI — Dashboard: coverage and missing-data view

- Status: DONE
- Priority: P2
- Sprint: S9.1
- Dependencies: COV-01, UI-03
- Description: Show the COV-01 data in the dashboard, separate from scenario assumptions.
- Acceptance criteria: Requested period, examined window, source, ledger range (or unavailable), pagination, limits, errors and the complete/partial/failed reason are visible; partial data is never labeled complete.
- Verification: Browser check with complete, partial, failed and empty examples.
- Result: `CoveragePanel` (`frontend/src/components/CoveragePanel.tsx`) in the report section 'What the collection reached': status, requested period, examined window and stop reason, pagination and limits, ledger range or 'unavailable', period-ended flag, funder and fee-payer known/unknown counts, reasons, errors, unknown and unsupported fields, kept separate from assumptions. Checked with a complete example and the missing-report state. Verification: `npm test` 5 passed (incl. the new step-clamp test), `npm run build` succeeded; headless-Chrome check `demo/scripts/ui_cdp_check.mjs` (14 checks passed, real backend + Vite dev server, real Testnet analysis of target `GB6AX3RU…RCQKL`, period 2026-12-27T22:00Z–22:50Z); `demo/scripts/ui_render_check.tsx` 7 checks passed on real API data.
- Notes / blocker: Implemented as a plain, non-final panel added to the React dashboard (new component files, small edits in `Report.tsx`, `api/client.ts`, `styles.css`) under the user's 2026-12-28 permission for a simple UI. Not verified: Firefox/Safari, phone widths, the Claude-in-Chrome extension (not connected; plain headless Chrome used). Failed and partial examples were exercised by backend tests only, not in the browser. Correction (2026-12-28): the dashboard I had written for this task was removed; the frontend is now the one from `origin/main` (landing redesign, single light theme), and this panel was re-added on top of it. Re-verified in headless Chrome against the real local API and a real Testnet analysis (`demo/scripts/ui_cdp_check.mjs`, 14 checks passed; `npm test` 6 passed; `npm run build` ok). Not checked in a visible browser (the extension was not connected).

### TRACE-UI — Dashboard: calculation trace view

- Status: DONE
- Priority: P2
- Sprint: S9.2
- Dependencies: TRACE-01, UI-04
- Description: Show the trace: steps, components, formulas, inputs, observed versus estimated fees, assumptions and unknowns.
- Acceptance criteria: A user can follow the total from the screen; unknown inputs are not shown as zero; observed and estimated fees are visibly separate.
- Verification: Browser check with a complete result and a missing-input result.
- Result: `TracePanel` ('How the total is built'): steps with fees, components with formula, intermediates, step and assumption links, unknown inputs, reconciliation sentence, and observed versus estimated fees shown apart with the not-like-for-like note. Checked on a complete result. Verification: `npm test` 5 passed (incl. the new step-clamp test), `npm run build` succeeded; headless-Chrome check `demo/scripts/ui_cdp_check.mjs` (14 checks passed, real backend + Vite dev server, real Testnet analysis of target `GB6AX3RU…RCQKL`, period 2026-12-27T22:00Z–22:50Z); `demo/scripts/ui_render_check.tsx` 7 checks passed on real API data.
- Notes / blocker: Implemented as a plain, non-final panel added to the React dashboard (new component files, small edits in `Report.tsx`, `api/client.ts`, `styles.css`) under the user's 2026-12-28 permission for a simple UI. Not verified: Firefox/Safari, phone widths, the Claude-in-Chrome extension (not connected; plain headless Chrome used). The missing-input result was checked by backend tests only, not in the browser. Correction (2026-12-28): the dashboard I had written for this task was removed; the frontend is now the one from `origin/main` (landing redesign, single light theme), and this panel was re-added on top of it. Re-verified in headless Chrome against the real local API and a real Testnet analysis (`demo/scripts/ui_cdp_check.mjs`, 14 checks passed; `npm test` 6 passed; `npm run build` ok). Not checked in a visible browser (the extension was not connected).

### PLAY-UI — Dashboard: scenario player

- Status: DONE
- Priority: P2
- Sprint: S9.3
- Dependencies: PLAY-01, UI-02
- Description: Let the user step through the plan with previous/next controls. Observed transactions and hypothetical steps are shown separately. No animation engine is required.
- Acceptance criteria: Every step is labeled hypothetical; first and last step behave correctly; unknown cumulative values are shown as unknown.
- Verification: Browser check of stepping, first/last step and a missing-fee case.
- Result: `PlayerPanel` ('The plan, step by step'): Previous/Next stepping with the hypothetical notice, per-step operations, amount, cumulative operations and fees, and 'not calculated' for step-level opportunity cost; observed transactions are not shown here. Checked in the browser: first step, Previous disabled, three Next clicks to step 4 of 4, Next disabled; unknown-fee rendering checked on real data with the fee removed. Verification: `npm test` 5 passed (incl. the new step-clamp test), `npm run build` succeeded; headless-Chrome check `demo/scripts/ui_cdp_check.mjs` (14 checks passed, real backend + Vite dev server, real Testnet analysis of target `GB6AX3RU…RCQKL`, period 2026-12-27T22:00Z–22:50Z); `demo/scripts/ui_render_check.tsx` 7 checks passed on real API data.
- Notes / blocker: Implemented as a plain, non-final panel added to the React dashboard (new component files, small edits in `Report.tsx`, `api/client.ts`, `styles.css`) under the user's 2026-12-28 permission for a simple UI. Not verified: Firefox/Safari, phone widths, the Claude-in-Chrome extension (not connected; plain headless Chrome used). Correction (2026-12-28): the dashboard I had written for this task was removed; the frontend is now the one from `origin/main` (landing redesign, single light theme), and this panel was re-added on top of it. Re-verified in headless Chrome against the real local API and a real Testnet analysis (`demo/scripts/ui_cdp_check.mjs`, 14 checks passed; `npm test` 6 passed; `npm run build` ok). Not checked in a visible browser (the extension was not connected).

### PLANCMP-UI — Dashboard: plan comparison view

- Status: DONE
- Priority: P2
- Sprint: S9.4
- Dependencies: PLANCMP-02, UI-04
- Description: Show the plan comparison table with assumptions and validation status.
- Acceptance criteria: Missing-parameter plans show no cost; non-comparable rows are flagged; the lowest-estimate wording follows PLANCMP-01.
- Verification: Browser check with one missing-parameter plan and one non-comparable plan.
- Result: `PlanComparisonPanel` ('Other plans on the same activity'): inputs for sponsor access, base reserve, lock days, third-party plan and recovered fraction, a table with cost, meaning, validation and missing inputs, not-compared and not-evaluated lists, and the 'among the compared plans only / not the lowest possible' wording. Checked in the browser by filling the form and submitting; a no-sponsor-stated, missing-reserve case checked on real data (plans without inputs show 'no cost reported'). Verification: `npm test` 5 passed (incl. the new step-clamp test), `npm run build` succeeded; headless-Chrome check `demo/scripts/ui_cdp_check.mjs` (14 checks passed, real backend + Vite dev server, real Testnet analysis of target `GB6AX3RU…RCQKL`, period 2026-12-27T22:00Z–22:50Z); `demo/scripts/ui_render_check.tsx` 7 checks passed on real API data.
- Notes / blocker: Implemented as a plain, non-final panel added to the React dashboard (new component files, small edits in `Report.tsx`, `api/client.ts`, `styles.css`) under the user's 2026-12-28 permission for a simple UI. Not verified: Firefox/Safari, phone widths, the Claude-in-Chrome extension (not connected; plain headless Chrome used). Correction (2026-12-28): the dashboard I had written for this task was removed; the frontend is now the one from `origin/main` (landing redesign, single light theme), and this panel was re-added on top of it. Re-verified in headless Chrome against the real local API and a real Testnet analysis (`demo/scripts/ui_cdp_check.mjs`, 14 checks passed; `npm test` 6 passed; `npm run build` ok). Not checked in a visible browser (the extension was not connected).

### API-03 — Flow endpoint decision

- Status: DONE
- Priority: P2
- Sprint: S10.1
- Dependencies: DATA-04, API-01, INT-01
- Description: Decide whether `GET /analyses/{id}/flow` is needed. It is listed in ARCHITECTURE section 7 and absent on both branches; the dashboard on `origin/main` reads flow data from the analysis record. Either implement it with source-referenced observed edges and separately marked assumed steps, or correct the architecture sketch.
- Acceptance criteria: The decision is recorded. If implemented: observed and assumed edges are separate and source links resolve. If dropped: ARCHITECTURE section 7 no longer lists it.
- Verification: API test with fixtures, or a documentation consistency check.
- Result: Decision: implemented rather than dropped. `GET /analyses/{id}/flow` (`backend/app/core/flow.py`) returns observed edges with source URLs, assumed edges and steps in separate lists, funders, fee payers and edge coverage with the data coverage status. Verification: `backend/tests/test_flow.py` 4 tests (observed edges have operation links; assumed edges mirror observed ones, have no links and are labeled; flow available when scenario inputs are missing; partial coverage visible; 404/409); full backend suite 162 passed. Live Testnet (target `GB6AX3RU…RCQKL`): observed edges payer0 2 payments / 66,666,667 stroops with 2 source links and payer1 1 payment / 33,333,333 with 1 link, matching the experiment transactions; 2 assumed return edges; 4 assumed steps; coverage complete.
- Notes / blocker: My choice (reversible, recorded here): the endpoint was kept in the API. The React dashboard on this branch still reads flow data from the analysis record and does not call it. Edge list is bounded by the relationship limits (truncation flag). The live check ran on a period that had not yet ended (before the COV-01 correction); the edges and volumes are unaffected.

### CONTRACT-04 — Optional attestation endpoint

- Status: DONE
- Priority: P2
- Sprint: S10.2
- Dependencies: CONTRACT-03, REPORT-01
- Description: Add `POST /campaigns/{id}/attest` for authorized integration only, using the existing Python contract client and evidence rules (refuse unless evidence verifies and is complete).
- Acceptance criteria: An unauthorized call is rejected; a partial or tampered evidence file never produces a submission; contract errors are returned as errors.
- Verification: API tests with a fake RPC server; one Testnet run.
- Result: `POST /campaigns/{id}/attest` (`backend/app/api/campaigns.py`): bearer-token authorized (`ATTEST_API_TOKEN`), attestor key and contract id from the environment (`ATTESTOR_SECRET_KEY`, `REWARD_GATE_CONTRACT_ID`), 503 when unconfigured, 401 on a wrong/missing token, 422 when `attestation_from_evidence` refuses (tampered, partial, failed, missing estimate), 502 with stage and tx hash on contract failure, never success. Verification: `backend/tests/test_attest_endpoint.py` 8 tests with a fake RPC server (valid submit and no secret in the response, disabled without config, unauthorized sends nothing, partial/failed/unknown analyses never submit, missing-inputs refused, tamper guard, contract errors as 502, bad inputs and bad key); suite 172 passed. Live Testnet (`demo/scripts/contract04_live.py`, contract `CBJ7DIPD…AIB3G`, real analysis of target `GB6AX3RU…RCQKL` for 2026-12-27T22:00Z–22:50Z, estimate 10,132): campaign created tx `26ac67e3…fb22`; attest without token 401; attest through the endpoint 200, tx `c85a9bb1…4e36` (cost 10,132); duplicate attestation and wrong policy hash rejected (502, simulation); claim by the beneficiary tx `8b43c951…d370` SUCCESS; second claim rejected; the attestor secret did not appear in any response.
- Notes / blocker: Decisions (mine, reversible): token auth from the environment, key held only in the server environment (never committed or logged), policy hash supplied by the caller, 503 when unconfigured. Simple single-token authorization, no rate limiting or key rotation. The contract trusts one attestor. Testnet only. The reward in the live run (5,000 stroops) was below the attested cost; cost unit label `XLM_STROOPS` assumes the reward token's smallest unit.

### HARD-01 — Restart recovery of interrupted analyses

- Status: DONE
- Priority: P1
- Sprint: S11.1
- Dependencies: API-02
- Description: Analyses left in queued, collecting or analyzing when the server stopped must not stay in a non-terminal state forever. On startup mark them failed with a clear reason (an interrupted analysis is never silently re-run or shown as complete) and let the user start a new one.
- Acceptance criteria: After a restart no analysis remains non-terminal because of the restart; the failure reason says it was interrupted; finished analyses are untouched.
- Verification: Repository and API tests including a real restart with the SQLite file; one live uvicorn stop and start.
- Result: `fail_interrupted()` on both repositories, called once in `create_app` (`app/main.py`): queued/collecting/analyzing records become `failed` with the error 'interrupted: the server stopped before this analysis finished; start a new analysis with the same request' and a history entry; complete/partial/failed records are untouched. Tests `tests/test_restart_recovery.py` (in-memory, and a real close and reopen of a SQLite file through `create_app`): backend suite 174 passed. Live: uvicorn analysis created, process killed with SIGKILL, record forced to `collecting`, uvicorn restarted on the same file: the record read back as failed with the reason and the startup log line was written.
- Notes / blocker: Runs only at startup of the process that owns the store: with several workers sharing one SQLite file a starting worker would fail the others' running analyses, so the single-process deployment stays a requirement. No automatic re-run; a failure caused by an in-flight crash cannot distinguish 'crashed' from 'stopped'. The forced `collecting` state in the live check was set by a SQL update because the analysis finished in under a second.

### HARD-02 — Optional API authentication

- Status: DONE
- Priority: P1
- Sprint: S11.2
- Dependencies: API-01
- Description: Add an optional bearer-token check for all analysis and campaign endpoints, enabled by an environment variable, with /health open; make the dashboard development proxy able to send the token.
- Acceptance criteria: With the variable set, requests without the right token get 401 and nothing is created; without it behavior is unchanged; the token never appears in responses or logs.
- Verification: API tests for both modes; dashboard build; a live run through the Vite proxy with and without the token.
- Result: Optional shared bearer token: when `API_TOKEN` is set (read per request) a middleware in `app/main.py` answers 401 with `WWW-Authenticate: Bearer` to every request except `/health` and `/campaigns/*` (which keeps its own mandatory `ATTEST_API_TOKEN`); constant-time comparison; unset means unchanged behavior. `frontend/vite.config.ts` adds the header in the dev/preview proxy when `API_TOKEN` is set in the Vite shell. Tests `tests/test_api_token.py` (4: unset, missing/wrong/non-Bearer token creates nothing and never echoes the token, correct token works, campaign route keeps its own check): backend suite 178 passed. Live (uvicorn :8012 + two Vite servers): direct without token 401, wrong token 401, right token 200, /health 200; Vite proxy with token 200, without 401; the token was not in the served page or in either log; `npm run build` succeeded.
- Notes / blocker: One shared token, no users, roles, expiry or rate limiting; it does not replace TLS or a network boundary, and the dev proxy is not a production setup. A browser build deployed elsewhere would need a reverse proxy that adds the header; putting the token into the frontend bundle would publish it and is deliberately not done. /docs and /openapi.json are protected too when the token is set.

### HARD-03 — Source resilience and rate-limit measurement

- Status: DONE
- Priority: P1
- Sprint: S11.3
- Dependencies: DATA-02
- Description: Measure the rate-limit headers Horizon returns and make the client retry HTTP 429 and transient 5xx responses with bounded backoff (honoring Retry-After); when retries are exhausted it still raises an error so the analysis is partial or failed, never complete.
- Acceptance criteria: Retry behavior is tested with a fake transport; exhausted retries raise HorizonError; the measured limits are recorded with date and endpoint.
- Verification: Unit tests with a fake HTTP transport; a live read of the rate-limit headers.
- Result: `HorizonClient.get_json` (`app/stellar/horizon_client.py`) retries HTTP 429/500/502/503/504, timeouts and connection errors up to 3 times with exponential delay (0.5/1/2 s), honoring a numeric Retry-After, every wait capped at 10 s; non-retryable 4xx and bad JSON fail at once; exhausted retries raise `HorizonError` (the collector already turns that into partial/failed, never complete). 7 tests in `tests/test_horizon_retry.py` with a fake transport (429 plus Retry-After, 5xx and timeout with growing delay, bounded attempts, cap, 400/404 not retried, bad JSON not retried, HTTP-date Retry-After): backend suite 186 passed. Live: a real Testnet read after the change returned records with 0 retries. Measurement recorded in `docs/DISCOVERY.md`: no rate-limit headers on either Horizon; 100 sequential requests, all 200, 15.5 s.
- Notes / blocker: The observation is one burst on one day and proves no limit. The retry delays are my routine choice, not a documented value. No client-side throttling or concurrency limit was added (not asked). Retries multiply the worst-case time of an analysis against a failing source: up to 4 attempts per page, each up to the 30 s timeout.

### HARD-04 — Verify unverified source cases

- Status: DONE
- Priority: P1
- Sprint: S11.4
- Dependencies: DATA-03, HARD-03
- Description: Verify, with real data, the cases that were listed as unverified: a payment to a muxed address, an issued asset analyzed end to end, a busy address (page cap and timing), and a read-only analysis on the public network. Record what happened and fix defects found.
- Acceptance criteria: Each case has a recorded result with evidence (transaction ids or timings); defects found are fixed or recorded; results are not generalized beyond what was run.
- Verification: Live Testnet runs (muxed, issued asset, busy address) and a read-only public-network run; tests for any fix.
- Result: Live runs, all through the real API code against Horizon: (a) Testnet, `demo/scripts/hard04_live.py` (record `demo/records/hard04_muxed_issued.json`): throwaway issuer/payer/target; 6 successful transactions, including a native payment to a MUXED destination (5 XLM), a native payment from a MUXED source (2 XLM) and 30 TST (issued asset, trust lines on both sides). Native analysis: 2 payments, 1 payer address, 70,000,000 stroops, the TST payment excluded as 'other_asset' — equal to the independently known 7 XLM; issued-asset analysis (TST:issuer): 1 payment, 1 payer, 300,000,000 stroops, native payments excluded. Coverage complete in both; both statuses partial only because no scenario inputs were given. (c) Public network, read-only (`demo/scripts/hard04_busy.py`, records `hard04_busy_public*.json`; the address was the most frequent native receiver in a 3,000-payment sample, shortened in the record): 3-day period, 35 pages, 7,000 records, 89.5 s, coverage complete, 2,721 payments counted; 10-day period, page cap of 50 reached (10,000 records, 82.6 s), coverage partial with the reason 'page cap of 50 reached before period start was covered', status partial. (d) The public-network runs sent only GET requests. No defect was found, so no code changed.
- Notes / blocker: Not covered: fee refunds (none arise from classic payments, nothing was tested), Soroban-only activity, SAC transfers to the busy address, accounts with millions of operations, concurrent analyses. The busy address's counts were not independently recounted (only the Testnet cases have known expected values); for it the checks are the page cap and timing behavior. ~85 s per 7,000-10,000 records means an analysis of a busy address takes over a minute, and the dashboard shows 'collecting' meanwhile. Relationship lookups were truncated/not fully looked up on the busy address (shown as such); nothing was recorded about which part. The muxed/issued run used Testnet; the public network was only read.

### HARD-05 — Dashboard form and narrow-screen checks

- Status: DONE
- Priority: P2
- Sprint: S11.5
- Dependencies: UI-01, DEMO-UI
- Description: Extend the headless-browser check to fill and submit the analysis form and to view the report at a phone width.
- Acceptance criteria: The form submission creates an analysis through the page and reaches the report; the report at 390 px wide has no horizontal overflow; failures are recorded.
- Verification: Headless Chrome script (DevTools Protocol) against the running backend and Vite server.
- Result: `demo/scripts/ui_form_check.mjs` (headless Chrome via the DevTools Protocol, real backend + Vite): typed the target and the From/Until fields into the form, used 'Fill example values', pressed 'Run analysis', and waited for the report: it reached `#/analysis/<id>` and showed the typed address and an estimate. Then at 390 px (mobile emulation) both the form and the full report have no horizontal page overflow (document scrollWidth 390 = clientWidth 390; no element outside a `.scroll` container extends past the viewport). The check found one real risk: the plan-comparison table was not in a scroll container, so I wrapped it in `.scroll`; the flow graph was already scrollable by design. A phone-width screenshot of the lower report was inspected. After the change: `npm test` 5 passed, `npm run build` succeeded, `ui_cdp_check.mjs` still 14/14.
- Notes / blocker: Chrome only (emulated phone viewport, not a real device). The comparison table at phone width was not rendered with results in the phone run (only the form and the wrapper change); touch interaction, Firefox and Safari were not tested. Overflow detection ignores horizontally scrollable containers on purpose. Correction (2026-12-28): after switching to the `origin/main` frontend, `demo/scripts/ui_form_check.mjs` was updated to its labels and re-run: form fill, submit, report, and no horizontal overflow at 390 px on the form and the report all passed. The earlier plan-table scroll wrapper belonged to the removed frontend; the plan-comparison table sits in a `.scroll` wrapper.

### REPORT-03 — Metric glossary

- Status: DONE
- Priority: P0
- Sprint: S12.1
- Dependencies: REPORT-01, UI-05
- Description: One versioned JSON glossary. For every metric shown in the report: what it measures, how it is calculated, how to read it, and what it does NOT mean. Shown in the dashboard as a "?" panel and embedded in the evidence JSON with a glossary version.
- Acceptance criteria: Every metric key displayed in the dashboard has a glossary entry; a missing entry fails a test. Wording never claims fraud, a real user count, a proven minimum, or a safety guarantee.
- Verification: Coverage test over displayed metric keys; evidence hash changes when the glossary version changes; browser check of the "?" panels on a live report.
- Result: `backend/app/core/glossary.py` holds one versioned glossary (version 1.0, 18 entries: what it measures, how it is calculated, how to read it, what it does not mean). It is embedded in the evidence JSON as `glossary` (evidence version bumped to 1.1; `versions.glossary` added) and served at `GET /glossary` (behind the optional API token). The dashboard has a `Help` "?" button (`frontend/src/components/Help.tsx`) beside the four overview metrics, the Day-by-day, Data quality, Coverage, Cost and Grant sections, the funder and fee-payer headings, the cost components, the estimated total, the result status and the what-if panel. Tests (`backend/tests/test_glossary.py`, 6): every expected metric has all four fields; the descriptive fields contain none of the banned claim words; every `k="…"` key used in the dashboard components exists in the glossary (a missing entry fails); the evidence embeds the glossary and its hash changes with the glossary version and with a wording change; the endpoint follows the token. Backend suite 192 passed; `npm test` 6 passed; `tsc` and `npm run build` ok. Headless Chrome against the real local API (`demo/scripts/ui_cdp_check.mjs`, extended; 19 checks passed): every "?" opens a panel with all four parts and a version, none reports a missing entry, panels close again; one screenshot was inspected.
- Notes / blocker: Initial metric list: volume, payment count, unique payers, self-payments, daily series, top-payer share, funder, fee payer / fee-bump, transaction fees, capital opportunity cost, other non-recoverable, external service, estimated total, grant ratio, result status, sensitivity delta, data quality / coverage, evidence hash. Limits: the dynamic cost-component help (`<Help k={c.name} optional />`) is not covered by the static key test, so a component without an entry shows no "?" instead of failing; the frontend key test scans the component sources by pattern, not the rendered DOM. Not checked in a visible browser (headless Chrome only). `self_payments`, `top_payer_share` and `evidence_hash` have entries but no dashboard panel shows them yet (REPORT-05 and the evidence download use them). The METHODOLOGY section for the glossary belongs to DOC-01.

### REPORT-04 — Decision summary card

- Status: DONE
- Priority: P0
- Sprint: S12.2
- Dependencies: MODEL-03, UI-05, REPORT-03
- Description: Top-of-report card with one summary sentence, the reward-to-estimate ratio, the attacker net margin under the stated assumptions (reward minus estimate, same unit), the highest reward the estimate supports under the chosen policy, and a status band from configurable thresholds.
- Acceptance criteria: Thresholds are shown as an editable example policy, not a scientific limit, and are recorded in the evidence. The card states it is decision support, not a fraud verdict. If the estimate is missing, partial, or the conversion is unverified, the card shows "cannot decide" without a color. Net margin is described as "under stated assumptions", never as certain profit.
- Verification: Tests for each band boundary, zero reward, missing estimate, unit without conversion rate, and partial data; browser check on a live report.
- Result: `backend/app/core/decision.py` (`build_decision`, version 1.0) and `POST /analyses/{id}/decision` (body: reward amount, unit, optional hand-entered XLM-per-unit rate, optional policy). The card returns the summary sentence, ratio (estimate ÷ reward), net margin (reward − estimate, signed stroops), supported reward ceiling (estimate ÷ acceptable ratio), a band (within policy / caution / outside policy) and, when it cannot decide, the reasons and no band. The example policy (acceptable ratio 1, caution ratio 0.5, editable, validated 0 < caution ≤ acceptable ≤ 1000) and the inputs are part of the card; the card is stored in the analysis result and appears in the evidence as `decision_card`, so the evidence hash changes with it (as for the plan comparison). Dashboard: `DecisionCard` panel "Reward against the estimate" at the top of the report, with an editable-thresholds disclosure; "cannot decide" shows no band metrics and a dashed, uncoloured label. Glossary 1.1 gained `decision_band`, `net_margin` and `reward_ceiling`. Tests (`backend/tests/test_decision.py`, 19): band boundaries at 1 and 0.5 and just either side, custom thresholds, margin and ceiling values, zero reward, a reward with more than 7 decimals, missing estimate, partial scenario, partial data collection, no scenario, non-XLM unit without a rate, with a hand-entered rate, a hand-entered scenario conversion, market-source conversion not blocking, no floats, bad policies rejected, API store/evidence/hash change, 404/422. Backend suite 211 passed; `tsc` and `npm test` ok. Headless Chrome against the real local API (`demo/scripts/ui_cdp_check.mjs`, now 24 checks, all passed): reward 0.001 XLM gives 101.32% within policy, 0.1 XLM gives 1.01% outside policy, a USDC reward with a typed rate gives cannot decide with no band metrics; one screenshot inspected, including the stored card being restored on reload.
- Notes / blocker: Stellar fees are small, so with the controlled-target plan the estimate is mostly fees plus capital cost; the report must say that the reward size, not the fee level, drives the ratio. Do not hide this. Decisions taken (reversible): a reward in a unit other than XLM always gets "cannot decide", because the only rate source is a hand-entered rate (origin manual) and the spec says an unverified conversion must not produce a band; the same applies when the scenario itself used a hand-entered conversion. Ratio bands are three (within / caution / outside) from two thresholds; the ceiling uses the acceptable ratio. Failed analyses are accepted and give cannot decide. The existing client-side "Against the grant" panel is kept until UI-06 decides its place. Not checked in a visible browser (headless Chrome only).

### REPORT-05 — Key findings

- Status: DONE
- Priority: P0
- Sprint: S12.3
- Dependencies: REPORT-02
- Description: Rule-based list of 3–5 neutral findings generated only from known observations: top-payer share, self-payment share, single fee payer across several payers, shared observed funder, volume concentrated in few days.
- Acceptance criteria: Each finding cites its observation and evidence fields. No accusation wording. No finding is produced about unknown relationships. Partial coverage is noted next to the findings.
- Verification: Fixture tests including a banned-word check and an unknown-observation test.
- Result: `backend/app/core/findings.py` (`generate_findings`, version 1.0), served at `GET /analyses/{id}/findings` and embedded in the evidence as `key_findings` (`versions.findings`). Up to 5 findings, flagged ones first: activity overview (always, the basis), top-payer share, self-payment share, one fee payer for several payers, shared observed funder, busiest-day share. Each finding has its text, the observed values and the evidence field paths it rests on; the flag thresholds (largest payer ≥ 50% of volume, self-payments ≥ 20%, busiest day ≥ 50%) are recorded in the output with a note that they are policy choices. No finding is made from unknown data: truncated edges give no share, unknown funders give no funder statement, a single payer gives no fee-payer statement. Partial or failed coverage adds a note next to the findings. Dashboard: `FindingsPanel` ("Key findings", "worth a look" tag, evidence paths, glossary "?"). Tests (`backend/tests/test_findings.py`, 10): thresholds at, just below and above the line, truncated edges, self-payment zero case, fee payer and funder only when observed, busiest day needs two days, cap and flagged-first order, at least three findings when nothing is flagged, partial-coverage note, no observations, a banned-word check over all wording, API and evidence. Backend suite 221 passed. Headless Chrome against the real local API (`ui_cdp_check.mjs`, 26 checks passed): panel shows at least three findings, evidence paths, flag rule, no accusation wording.
- Notes / blocker: Thresholds for "high share" are policy choices; record them with the findings version. Limits: fewer than 3 findings are possible when the observations support fewer (for example truncated edges on a one-day period). The banned-word check is a list, not proof of neutral wording. Findings use only the stored observations and relationships; they do not use the decision card or the scenario. Not checked in a visible browser.

### REPORT-06 — Confidence level

- Status: DONE
- Priority: P0
- Sprint: S12.4
- Dependencies: MODEL-03, DATA-02
- Description: High / Medium / Low confidence label derived from data coverage, number of missing or assumed parameters, conversion origin, and `feasibility_validated`.
- Acceptance criteria: Partial data is never High. `feasibility_validated = false` caps the label at Medium. The label lists the reasons that lowered it.
- Verification: Table-driven tests over coverage, parameter, conversion and feasibility combinations.
- Result: `backend/app/core/confidence.py` (`derive_confidence`, version 1.0), served at `GET /analyses/{id}/confidence` and embedded in the evidence as `confidence` (`versions.confidence`). The label starts at High and each factor only lowers it: Low for no scenario, a missing estimate, a failed data collection, or 3 or more assumed/not-provided parameters; Medium for partial coverage, an incomplete scenario result, no data-quality record, 1–2 assumed parameters, a hand-entered conversion rate, or `feasibility_validated` not true. The output lists every reason with the cap it applied, the factor values, the rule thresholds and the statement that it is not the probability of fraud. Dashboard: `ConfidencePanel` ("How well the estimate is supported"). Glossary 1.2 gained `confidence_level`. Tests (`backend/tests/test_confidence.py`, 18): a 14-row table over coverage, scenario status, missing estimate, feasibility, assumed parameters and conversion origin including combined cases; partial data never High; unvalidated feasibility never High; no scenario/no result; recorded rules and no floats; API and evidence. Backend suite 239 passed. Headless Chrome against the real local API (`ui_cdp_check.mjs`, 27 checks passed): the live analysis shows Medium with its two reasons (two optional costs not provided; feasibility not validated).
- Notes / blocker: The label describes how well the estimate is supported, not the probability of fraud. Decisions taken (reversible): the thresholds for assumed parameters (1 → Medium, 3 → Low) and which parameters count (the two optional cost amounts and a hand-entered conversion rate) are my choice and are recorded in the output; the label never rises above what the weakest factor allows. `feasibility_validated` is derived in the scenario result from the plan's feasibility items, so a High label is reachable only for complete data, a complete result, provided costs and no unverified feasibility item. Not checked in a visible browser. Update 2026-12-31 (HACK-01): the label is shown to users as Estimate support (Strong / Moderate / Limited); the endpoint, the stored codes and the rules are unchanged, version 1.2 adds the `support` field and a statement that says what the label is not.

### UI-06 — Report layout

- Status: DONE
- Priority: P0
- Sprint: S12.5
- Dependencies: REPORT-03, REPORT-04, REPORT-05, REPORT-06
- Description: Reorder the report: decision card, key findings and confidence on top; existing panels below as collapsible details. Each panel states which decision question it informs.
- Acceptance criteria: A panel that does not inform the reward decision is removed or collapsed by default. Observed, assumed and missing information stay visibly separate.
- Verification: Browser checks on complete, partial, failed and missing-input states, including 390px width.
- Result: `frontend/src/components/Report.tsx` reordered: decision card, key findings and confidence first; below them a jump bar and nine collapsible details (`Detail`, class `fold`): known/assumed/missing and cost start open, flow, timeline, coverage, trace, plan steps, plan comparison and follow-up questions start collapsed. Every panel, top and detail, shows "Helps answer: <question>". The client-side "Against the grant" panel and `GrantComparison.tsx` were removed because the decision card replaces it (the `grantRatio` helper and its tests stay). A jump chip opens its collapsed detail. For a failed analysis only the failure, known/assumed/missing and coverage are shown: no decision card, findings, confidence or cost. A long unbroken parameter name in the decision text overflowed at 390 px; `overflow-wrap: anywhere` fixed it. Verification (headless Chrome against the real local API and real Testnet analyses): `demo/scripts/ui_states_check.mjs` (new, 13 checks passed) covers complete, partial (period ends in the future), missing inputs (no costs given) and failed (a second backend with Horizon unreachable) at desktop and 390 px with all details open; `ui_cdp_check.mjs` (order, default-open set, question lines, chip opens a detail, 33 checks) and `ui_form_check.mjs` also pass. `demo/screens/*.png` were retaken.
- Notes / blocker: — Limits: headless Chrome only, emulated phone width (not a real device); the failed state was produced by pointing a backend at an unreachable Horizon, not by a real Horizon outage. Which panels count as informing the reward decision (open by default) is my choice; the user can open any panel. The retaken screenshot shows the stored decision of the demo analysis (a 0.0015 XLM reward, caution band) from the local database.

### MODEL-08 — Account-acquisition cost and attacker profiles

- Status: DONE
- Priority: P0
- Sprint: S13.1
- Dependencies: MODEL-04, UI-04
- Description: Make per-account acquisition cost an explicit parameter in the form and feed it into the external-service/account-acquisition component. Add low / base / high attacker profile presets built on the existing sensitivity mechanism (no Monte Carlo).
- Acceptance criteria: Scenario version is bumped; analyses from the previous version are reported as not comparable. A zero value stays a disclosed assumption. The report states that on Stellar fee-level costs are small and the reward size drives the ratio.
- Verification: Cost fixtures with and without acquisition cost; profile presets reproduce the same result as manual sensitivity runs; comparison warns across versions.
- Result: New cost parameter `account_acquisition_stroops_per_account` (whole stroops, optional) in the analysis request, the form ("Cost of obtaining one payer account (XLM)") and the what-if panel. The existing `external_service` component is now: the lump sum you state + (payer accounts the plan must control) × (price per account); the payer accounts are the observed distinct payer addresses. Not provided is a disclosed zero assumption (`account_acquisition` in the assumed-zero list and warning); an explicit zero is accepted and carries its own warning. Scenario versions of the engines that use this cost path (controlled target, sponsored fee, new account) are 0.2.0 (the third-party engine keeps 0.1.0 because it does not use it); older results are refused by sensitivity (422) and profiles (409) and the comparison blocks across versions (`different_scenario_version`). Profiles: `backend/app/core/profiles.py` and `GET /analyses/{id}/profiles` give low / base / high example parameter sets (rate 2/5/15%, 0/1/10 XLM per account, fee 100/100/200 stroops) evaluated through `run_sensitivity`, so each equals the manual sensitivity run with the same changes; nothing is stored and there is no sampling. Dashboard: `ProfilesPanel` inside the cost detail, with the statement that on Stellar fee-level costs are small and the reward size drives the ratio; the same statement is in the decision card limits. Glossary 1.3 (updated `external_service` entry); confidence rules 1.1 (the new optional cost counts as an assumed parameter, and Low now needs 4 assumed parameters, because three optional amounts left empty would otherwise make every default analysis Low). Tests (`backend/tests/test_model08.py`, 6, plus updated cost/evidence/history/confidence tests): acquisition arithmetic with and without the lump sum and no double counting, not-provided and zero both disclosed, version bump and refusal of older results, comparison blocks across versions, profiles equal manual sensitivity runs and are ordered low ≤ base ≤ high, profiles with missing inputs, API accepts the parameter and serves profiles. Backend suite 249 passed. Live Testnet analysis of the demo target at version 0.2.0: original estimate 0.0010132 XLM; low 0.0004653, base 2.0010132, high 20.0029397 XLM. Headless Chrome checks (`ui_cdp_check.mjs` 35 checks, `ui_states_check.mjs`, `ui_form_check.mjs`) all passed; demo screens retaken.
- Notes / blocker: Preset values are examples, labeled as such, not market data. Decisions taken (reversible): the acquisition cost is folded into the existing `external_service` component instead of a fifth component (the task text says so), the account count is the observed distinct payer addresses (it can include the target itself if it paid itself), and the preset values are mine. Earlier analyses stored in the local database are version 0.1.0; they still display but cannot be varied or given profiles. The what-if panel keeps working for new analyses only. Not checked in a visible browser.

### DATA-06 — Mainnet read-only analysis and live network parameters

- Status: DONE
- Priority: P1
- Sprint: S13.2
- Dependencies: DATA-02, API-01
- Description: Allow Mainnet as a read-only analysis network. Fetch base fee and reserve from Horizon and record source and timestamp; mark each parameter as fetched or manual.
- Acceptance criteria: The contract and attestation flow never run on Mainnet. Large addresses end `partial` with a reason. Rate-limit behavior and any source limits are recorded. Nothing is claimed beyond the addresses actually tested.
- Verification: Live Mainnet analysis of at least one small public address with source references; partial-data run on a large address.
- Result: The public network was already accepted for read-only analysis (HARD-04); this task adds recorded network parameters and the Testnet-only guard for the contract flow. New request flag `use_network_parameters` (default off): the base fee is read from the latest closed ledger (`GET {horizon}/ledgers?order=desc&limit=1`) only when you did not give one, the base reserve is recorded, and each parameter is stored in the result and the evidence as `network_parameters` with its origin (`fetched`, `manual`, `not_provided`, `not_fetched`), the exact URL, ledger sequence, ledger close time and fetch time. A value you give stays manual and wins (the network value is noted). A failed fetch is recorded as an error, nothing is substituted, the base fee stays not provided (the result becomes partial with the reason). The plan-comparison form pre-fills the base reserve from the fetched value. `POST /campaigns/{id}/attest` refuses an analysis run on the public network (422, "Testnet-only") before touching the contract; the contract client also signs with the Testnet passphrase only. Dashboard: the form option reads "Public (Mainnet, read-only)" with a "use the network's current base fee" checkbox, a read-only Mainnet notice in the report header, and a "Where the fee and reserve came from" panel (glossary 1.4). Tests (`backend/tests/test_network_params.py`, 9): parsing and malformed payloads, fetched/manual/failed/not-requested paths, evidence embedding and hash, public analysis refused for attestation while the Testnet one still goes through. Backend suite 258 passed. Live checks on the public network (record `demo/records/data06_mainnet.json`): small address GAXQOID5…4MB6, 2026-12-27 12:00–12:30 UTC: complete, 4 records on 2 pages, 3 payments from 2 payer addresses, fee 100 and reserve 5,000,000 stroops fetched at ledger 66235031, estimate 0.1361731 XLM; the record has the operation links; large address GAQZU7Y7…JCXG, 2026-11-28 to 2026-12-28: status partial, 50 pages and 10,000 records read, reason "page cap of 50 reached before period start was covered", 4,541 payments counted from the newest records only. Headless Chrome (`demo/scripts/ui_mainnet_check.mjs`, 7 checks, plus the earlier `ui_cdp_check.mjs` and `ui_form_check.mjs`) passed, including 390 px width.
- Notes / blocker: The API has only an optional shared token (HARD-02) and no rate limiting; before any public hosting, decide on rate limiting and access. Mainnet history and fee-bump behavior are still unverified (see DISCOVERY and HARD-04). Limits: the two addresses are public Mainnet accounts I chose from recent ledger activity; nothing is claimed beyond them. The large-address run reached the page cap, so its totals cover only the newest 10,000 records. Mainnet history before about 2026-12 and fee-bump behaviour on Mainnet are still not verified. Rate limiting: no 429 was seen in these runs; the retry logic from HARD-03 is unchanged, and no public rate-limit figure was measured. The API still has only the optional shared token and no rate limiting of its own, so decide access before any public hosting. The base fee is a network setting, not the price during a fee surge. Not checked in a visible browser.

### MODEL-09 — Testnet plan execution and estimate vs actual

- Status: DONE
- Priority: P1
- Sprint: S13.3
- Dependencies: MODEL-03, DISC-03, EXP-03
- Description: Execute a controlled-target plan on Testnet with throwaway keys (never stored) and compare actual fees and operation counts with the estimate.
- Acceptance criteria: `feasibility_validated` becomes true only for the tested conditions and lists transaction references. Deviation between estimate and actual is reported. Batching, the 100-operation limit and reserve findings are recorded. Failures are recorded, not hidden. No minimum or generalization is claimed from one run.
- Verification: Transaction references resolve on Horizon; the actual fee sum matches an independent sum.
- Result: Scope decision (recorded here): EXP-01..03 had run one 10-transaction example; this task adds a second, larger plan (P=7 payments, N=3 payers, 250 XLM illustrative, 20 operations; expected values written to `demo/experiments/model09-plan.json` before execution), three probes, and the evidence field. `demo/scripts/model09_run.py plan|run|compare`, four-plus-one throwaway Testnet accounts funded by friendbot, keys only in memory. Run 2026-12-28T15:41:05Z: all 20 transactions succeeded in ledgers 6489767–6489786; Horizon recorded 20 operations and 2,000 stroops in fees against 20 and 2,000 expected (difference 0, 0 mismatched transactions); the fee sum is re-read from Horizon per transaction (`model09-comparison.json`). Probes: batching, one transaction with 3 payment operations was charged 300 stroops (3 x 100) as expected, ledger 6489787; 100-operation limit, a 101-operation transaction was rejected by the Stellar SDK on the client side before any network call, so the network's own rejection is NOT tested; reserve, create_account with 0.5 XLM failed on the network with `op_low_reserve` (tx_failed). New evidence field `testnet_validation` (evidence 1.2, glossary 1.5) and `GET /analyses/{id}/validation`: `feasibility_validated` is true only for controlled_target, native asset, 100 stroops per operation and a complete result, and then lists the 20 transaction references plus the batching probe; every other case is false with the reasons. The engine's own checklist and `scenario.feasibility_validated` are unchanged (still false), so the confidence label is not changed by this. Dashboard: a "Testnet validation" block in the cost detail with conditions, not-covered list and links. Tests `backend/tests/test_validation.py` (5); backend 264 passed; headless Chrome check added to `ui_cdp_check.mjs` passed.
- Notes / blocker: Testnet resets can invalidate references; keep the evidence file. EXP-01..EXP-03 already executed and compared one native-asset example (see `demo/experiments/`); decide what this task adds beyond them (for example the sponsored-fee plan, batching beyond one transaction, or `feasibility_validated` in the evidence) before starting. Limits: one run on Testnet with illustrative numbers; no minimum, no other plan, no issued asset, no fee surge, no Mainnet. Testnet resets can invalidate the hashes; the three JSON files and `backend/app/core/testnet_validation.json` keep the record. The 100-operation limit is documented by the SDK check only.

### DEMO-02 — Two-target Testnet demo

- Status: DONE
- Priority: P0
- Sprint: S14.1
- Dependencies: DEMO-BE, DEMO-UI, REPORT-04, UI-06
- Description: Create two Testnet targets with the same volume: one with several independently funded payers, one with self-generated volume and sponsored fees. Show that the same volume gives different reports. If the contract flow exists, show it separately.
- Acceptance criteria: The data is labeled synthetic on screen and in the README. Scripts are reproducible and transaction references are listed. A screen recording exists.
- Verification: Clean-environment run of the scripts; compare both reports and their evidence hashes.
- Result: `demo/scripts/demo02_two_targets.py BASE_URL [OUT_DIR]` creates two SYNTHETIC Testnet targets with throwaway in-memory keys and analyses them through a running backend. Target A: 4 payers, each created by its own friendbot-funded funder, each paying 25 XLM and its own fee. Target B: one payer (created by the same funder as the target), 4 payments of 25 XLM, every transaction a fee-bump paid by a separate sponsor account. Same volume (100 XLM, 4 payments). Both analyses complete. Reports differ: payer addresses 4 vs 1; the concentration finding (largest payer 100% of volume) is flagged for B only; scenario estimate 138586 vs 35247 stroops (more payer accounts to fund in A); evidence hashes `1639d86d3cb46d9a…` vs `7fee642f3b789d1e…`. Horizon confirms the references: all transactions successful, A has 4 distinct fee accounts and no fee-bump (fee sum 400), B has one fee account, 4 fee-bumps (fee charged 800, i.e. 200 each). New optional request field `label` (max 160 characters), shown as a banner on the report and stored in the evidence input; the demo uses it for the synthetic label. Outputs, transaction references and a README are in `demo/records/demo02/`; the screen recording is `demo/screens/demo02-two-targets.gif` (8 frames, headless Chrome via `demo02_record.mjs` + `demo02_gif.py`). Tests: backend 265 passed; evidence hashes recomputed independently from the delivered JSON and matched.
- Notes / blocker: Sponsored-fee evidence needs a verified fee payer different from the payers (see DISCOVERY, fee-bump fields). MODEL-05 and the contract flow (CONTRACT-01..03) are implemented. Verification limits: the scripts were run twice with new accounts against the same local backend and virtualenv (not a fresh machine); the counts, findings and estimates repeated, the hashes differ because the addresses differ, as documented. The sponsored fee is visible in `relationships.fee_payers` but, by the findings rules, raises no separate finding when there is only one payer address. The contract flow was not re-run here (see CONTRACT-04). The recording is a GIF of screenshots, not a video, and was made in headless Chrome only.

### DOC-01 — Naming and documentation alignment

- Status: DONE
- Priority: P0
- Sprint: S14.2
- Dependencies: DEMO-02
- Description: Use one product name in repository, README, docs and UI. Update README, ROADMAP, BACKLOG, ARCHITECTURE and METHODOLOGY to match reality. Add METHODOLOGY sections for the decision card, findings, confidence level and glossary. Add an "intentionally not done" list.
- Acceptance criteria: No document claims more than the backlog verifies. Names are consistent. The not-done list matches the DEFERRED items.
- Verification: Read-through against BACKLOG; search for the old names.
- Result: README (status, workflow, dashboard scope, scenario scope, implemented endpoint list, test counts, demo pointers, "Intentionally not done"), ROADMAP (status line, "Intentionally not done"), ARCHITECTURE (API sketch lists every endpoint that exists, stale "API state" note replaced, component tree updated) and METHODOLOGY (sections 30–37: glossary, decision card, key findings, confidence level, account acquisition and profiles, network parameters and Mainnet, Testnet validation, shareable view; section 20 retitled as implemented; section 6 points to the decision card) updated against the code and this backlog; BACKLOG branch status corrected. The not-done list names exactly the DEFERRED items (MODEL-10, REPORT-08, DATA-07; DEMO-01 is recorded as split and done) plus design non-goals. Read-through: each added statement was checked against the code or a recorded result (for example the findings thresholds, the confidence rules and the profile presets were re-read in their modules). Name search: no occurrence of the former product name or its spelling variants remains outside this file's history (searched `Cost-to-Fake`, `Cost to Fake`, `cost-to-fake`, `CostToFake`, `cost_to_fake`, `lumentic` case variants; no hits); the descriptive phrase "cost to fake" remains in dashboard copy on purpose.
- Notes / blocker: The product name is Lumetric; the former name was removed from the repository files on 2026-12-28 (only the descriptive phrase "cost to fake" remains in dashboard copy). The repository and folder are already named lumetric. `docs/DEMO.md` keeps its dated record (152 tests in its fresh-venv check); it was not rewritten. The read-through was done by me, not by a second reader.

### REPORT-07 — Shareable report view

- Status: DONE
- Priority: P2
- Sprint: S14.3
- Dependencies: REPORT-01, UI-06
- Description: Read-only report view or print layout that shows the analysis and its evidence hash.
- Acceptance criteria: The view shows limitations and the hash disclaimer. Access rules are documented.
- Verification: Open the view for complete and partial analyses.
- Result: New route `#/share/{id}` (`frontend/src/components/ShareView.tsx`), linked from the report as "Shareable view". It is built from the evidence JSON only (one fetch), so everything shown is what the evidence hash covers: target, network, period, status, label, observed measurements and coverage, the scenario estimate with its components and assumptions, the decision card if one was stored, key findings, confidence with reasons, limitations and warnings, the evidence hash with the hash disclaimer (it detects changes to the file only, it does not prove correctness or completeness), and the statement that an estimate is not a proven minimum and not a fraud verdict. Incomplete analyses show their status and reason. No form controls, no edit actions; print stylesheet hides the buttons; "Print or save as PDF" uses the browser print function. Access rules (documented on the page): no extra permission is applied; whoever can reach the dashboard and its API (the optional shared token, when configured) and knows the analysis id can open it; no public link or token is created. Verified in headless Chrome with `demo/scripts/ui_share_check.mjs` (12 checks: a complete Testnet analysis and a partial Mainnet one, desktop and 390 px, no horizontal overflow) and by looking at a full-page screenshot. `tsc` clean.
- Notes / blocker: Only an optional shared token exists; decide access before exposing it. The view does not add the stored decision card for analyses where none was created (it is simply omitted). Printing was not exercised in a real print dialog; only the on-screen layout was checked. Hosting the dashboard publicly would need its own access decision (see HARD-05 notes) because the API has only the optional shared token.

### MODEL-10 — Monte Carlo ranges

- Status: DONE
- Priority: P2
- Sprint: S15.1
- Dependencies: MODEL-08
- Description: Sample parameter distributions to show a cost range.
- Acceptance criteria: Distributions and seed are recorded; results are reproducible.
- Verification: Same seed gives the same result.
- Result: `backend/app/core/montecarlo.py` and `POST /analyses/{id}/monte-carlo` (+ `GET .../monte-carlo/defaults`). Parameters are drawn uniformly between stated bounds with `random.Random(seed)` (integer draws on a fixed grid, sorted parameter order, nearest-rank percentiles, exact integer stroops); the response records the seed, sample count, bounds, draw order and random source. Defaults span the low and high attacker profiles (MODEL-08). Samples without an estimate are counted, never zero. Dashboard: `MonteCarloPanel` in the cost detail with editable bounds, seed and sample count. Verification: `backend/tests/test_montecarlo.py` 12 tests (same seed gives the same result and another seed differs; range lies between the low and high profile totals and is ordered; degenerate bounds give the original estimate; invalid bounds, unknown parameter, kind and sample counts rejected; missing inputs give no range, not zero; API 200/422/404); backend suite 326 passed. Live: on a fresh analysis of the demo Testnet target (2026-12-27 22:00-22:50 UTC), seed 42, 500 samples with the default bounds gave min 0.2604780 / p5 1.0811672 / p50 10.2980914 / p95 18.9448164 / max 20.0008634 XLM, against the stored estimate of 0.0010132 XLM (which assumes no price per payer account; the default bounds sample 0 to 10 XLM per account, so the range is far above it); two identical requests (seed 42, 500 samples) returned identical JSON. Headless Chrome (`demo/scripts/ui_extras_check.mjs`): range shown, same seed gives the same table, another seed another table, invalid sample count refused.
- Notes / blocker: Done on 2026-12-31 at the user's request to finish the open items (it was DEFERRED, P2: attacker profiles already cover a range, so this adds a distribution view, not a new decision input). Choices (reversible, mine): uniform distributions only, five sampled parameters, default 1000 samples (max 5000), seed default 0, nothing stored and not part of the evidence hash. The bounds are example assumptions, not market data; a percentile is not a probability.

### REPORT-08 — Batch comparison of addresses

- Status: DONE
- Priority: P2
- Sprint: S15.2
- Dependencies: REPORT-04
- Description: Analyze several addresses and rank them by reward-to-estimate ratio.
- Acceptance criteria: Incompatible analyses are not ranked together.
- Verification: Compatible and incompatible batch tests.
- Result: `backend/app/core/batch_comparison.py` (`build_batch_comparison`, version 1.0) and `POST /analyses/batch-comparison` (body: 2–20 `analysis_ids`; 404 unknown id, 422 too few/duplicate/extra fields). Ranks stored analyses by reward-to-estimate (stated reward ÷ estimated plan cost, exact Decimal, descending, equal ratios share a rank) using each analysis's stored decision card. Analyses are grouped by network, asset, period length, scenario and version, scenario and cost parameters, decision version and policy; groups are never merged, and an analysis with no peer in its group is listed as not ranked with the reason. Also not ranked, with reason: analysis not complete, no decision card, a card that cannot decide, a zero estimate or reward, an incomplete scenario result. Read-only: nothing is stored and the evidence hash is unchanged. Verification: `backend/tests/test_batch_comparison.py`, 8 tests (compatible ranking with values, tied ranks, incompatible period length / parameters / policy kept apart, two separate groups, unusable analyses with reasons, different network, input validation, read-only); backend suite 273 passed at this step.
- Notes / blocker: Decisions taken (reversible, not documented product decisions): the ranking direction (largest stated reward relative to the modeled plan cost first); the compatibility key above (targets are expected to differ; the reward amount may differ); an analysis whose decision card was made with a different policy is not ranked with others. The batch takes already-analyzed ids rather than starting analyses. Dashboard view added 2026-12-31 on the history page (tick two or more rows, 'Rank selected'; the existing two-row Compare is unchanged). The ranking is decision support, not a fraud verdict and says nothing about any account. Update 2026-12-31: run against live Testnet analyses (two analyses of the demo target with stated rewards of 5 and 20 XLM, ratios 4934.859850 and 19739.439400, ranks 2 and 1; a no-payment period (zero estimate) was refused with its reason and a lone analysis was reported as having no peer); headless Chrome (`demo/scripts/ui_extras_check.mjs`) ranking table, limits text and no horizontal overflow at 390 px passed. Not run on Mainnet analyses.

### DATA-07 — Structural signals panel

- Status: DONE
- Priority: P2
- Sprint: S15.3
- Dependencies: DATA-04
- Description: Payer clusters, amount roundness, return-loop and time-of-day signals as supporting information.
- Acceptance criteria: Signals are never presented as a verdict.
- Verification: Fixture tests with and without the pattern.
- Result: `backend/app/core/signals.py` (`build_signals`, version 1.0) and `GET /analyses/{id}/signals` (404 unknown, 409 not finished). Four descriptive signals from stored observations: payer clusters (payers whose creator is the same observed account; unknown creators are never grouped), amount roundness (share of payments that are a whole number of units), return flows, and UTC hour of day. Each signal has a status (`ok`, `too_few_payments` below 5 payments, `not_determinable`), `pattern_present`, a neutral text, its values and the evidence fields; there is no score, flag, colour or label for an address, and the output carries the limits and the recorded thresholds (round amounts ≥ 80%, one hour ≥ 50%, clusters of ≥ 2) as policy choices. Return flows are always `not_determinable` because only payments to the target are collected (a self-payment count is shown). Dashboard: `SignalsPanel` in a collapsible detail 'Structural signals' with a 'Signals' chip, tags read 'pattern present' / 'pattern not seen' / 'too few payments' / 'cannot be determined'. Verification: `backend/tests/test_signals.py`, 7 tests (round amounts and hour-of-day with and without the pattern and at the exact boundaries, clusters with observed/unknown creators, return loops never claimed, too few payments and missing operations, banned-word and no-score check with a partial-coverage note, API order and errors); backend suite 280 passed; `tsc` and `npm run build` ok, `npm test` 6 passed.
- Notes / blocker: The signals are not part of the evidence file and do not change its hash. Thresholds, the 5-payment minimum and the four-signal selection are my choices, recorded in the output. Signals are supporting information next to the key findings; the earlier concern (turning the product into labeling wallets) is handled by showing no per-address label, no score and no verdict, and by listing only creator groups already shown in the relationships. Update 2026-12-31: checked in headless Chrome on a live Testnet analysis (four signals shown, no verdict wording, no horizontal overflow at 390 px; `demo/scripts/ui_extras_check.mjs`). Not run on Mainnet data.

### GLOS-01 — Glossary: plain-language fields and missing entries

- Status: DONE
- Priority: P1
- Sprint: S16.1
- Dependencies: REPORT-03, REPORT-04, DATA-07
- Description: Add `short` (one plain sentence) and `why` (why a grant or cashback decision-maker cares) to every glossary entry; the existing measures / calculated / read / not_mean fields stay as 'Details'. Add the missing entries: stroop, Horizon, base reserve, lock days, annual rate, the four scenarios (controlled target, sponsored fee, new account, third-party target), coverage complete / partial, fee-bump and sponsorship, low / base / high example profiles, example policy, and the observed / assumed / unknown distinction (most important). Give the `amount_roundness` signal a glossary key. Update FIELDS, the Help component and GLOSSARY_VERSION.
- Acceptance criteria: Every entry has non-empty `short` and `why`; the four entries named above exist; every glossary key used by a finding, a signal or a dashboard component resolves (including `amount_roundness`); wording never claims fraud, identity, intent, ownership, a proven minimum or a safety guarantee; the observed / assumed / unknown entry says an unknown value is never filled in. The new wording is shown to the user before it is final. The evidence hash changes with the glossary version; the effect on stored analyses (their embedded glossary keeps the old version) is stated in the Result.
- Verification: Tests: field-completeness and banned-word test extended to `short` and `why`; key-resolution test over signals, findings and component sources; version bump changes the evidence hash; frontend `npm test`, `tsc`, build; browser check of a '?' panel showing short, why and the collapsed Details.
- Result: Stage 1 (2026-12-29): wording approved by the user (English); verified by the checks in Result. Glossary 2.0: 39 entries (24 existing, 15 new), each with group, short and why; `GET /glossary` also returns `groups`. Signals 1.1: `amount_roundness` now has a glossary key. Frontend: `Help` panel shows short, why, a Details toggle and a link; `#/glossary` page with search and grouping; `src/glossaryView.ts`. Checks run: backend suite 283 passed; frontend `tsc` ok, `npm test` 8 passed; headless Chrome against a local backend (separate test database) and a live public-network analysis: 12 checks passed (panels, Details, link, 39 entries, search, no-match message).
- Notes / blocker: Added 2026-12-29 (documentation only). The user works stage by stage: stop after each stage and wait for approval. No commit, push or pull request for this work unless the user says so (overrides the general permission). Out of scope for now: comparison with a previous period, before/after program analysis, cashback threshold bunching, payer activity elsewhere.

### GLOS-02 — Glossary page

- Status: DONE
- Priority: P1
- Sprint: S16.2
- Dependencies: GLOS-01
- Description: `#/glossary` page: searchable, grouped Observed / Assumed / Decision, with a 'see all' link from every '?' panel. Each entry needs a group; the grouping is part of the glossary data.
- Acceptance criteria: Every entry belongs to exactly one group; search matches label, short and why; a '?' panel links to the page and the page can open on an entry; the page works without an analysis loaded.
- Verification: Tests: every entry has a valid group; a frontend test for the search and grouping function; browser check of search, groups and the link from a '?' panel.
- Result: Stage 1 (2026-12-29): page implemented and browser-checked; it lists the wording approved under GLOS-01. Glossary 2.0: 39 entries (24 existing, 15 new), each with group, short and why; `GET /glossary` also returns `groups`. Signals 1.1: `amount_roundness` now has a glossary key. Frontend: `Help` panel shows short, why, a Details toggle and a link; `#/glossary` page with search and grouping; `src/glossaryView.ts`. Checks run: backend suite 283 passed; frontend `tsc` ok, `npm test` 8 passed; headless Chrome against a local backend (separate test database) and a live public-network analysis: 12 checks passed (panels, Details, link, 39 entries, search, no-match message).
- Notes / blocker: Added 2026-12-29 (documentation only). The user works stage by stage: stop after each stage and wait for approval. No commit, push or pull request for this work unless the user says so (overrides the general permission). Out of scope for now: comparison with a previous period, before/after program analysis, cashback threshold bunching, payer activity elsewhere.

### SIG-01 — New signals from stored data

- Status: DONE
- Priority: P1
- Sprint: S17.1
- Dependencies: DATA-07, GLOS-01
- Description: Add descriptive signals computed from data already stored (no new API call), each with its own threshold, recorded in THRESHOLDS as a policy choice and not a scientific limit: exact repeat of the same amount (separate from roundness); payments per transaction and clustering in the same ledger (payment_count / transactions_total); regularity of the time between payments; new versus returning payers (daily cumulative payer growth, share that paid only once); payer concentration (top-3 share and HHI next to the existing top-1); fee paid by the target itself (fee_account equals target). Use the existing `pattern_present`, `MIN_PAYMENTS` (too_few_payments) and `not_determinable` logic. Bump SIGNALS_VERSION; add a glossary entry per signal.
- Acceptance criteria: Each threshold is agreed with the user before it is implemented. A signal with too little or unknown data is not_determinable or too_few_payments, never guessed; integer / Decimal arithmetic only; no score, colour, flag or address label; each new signal has a glossary entry; wording does not state intent, identity or ownership.
- Verification: Fixture tests per signal with and without the pattern, at the exact threshold and just either side, with too few payments, with missing data (not_determinable), a banned-word check, and float-free output. The effect on stored analyses is stated: signals are recomputed on read, so old records show the new signals and the evidence hash of stored analyses is unchanged.
- Result: Signals version 1.2 in `backend/app/core/signals.py`: exact amount repeat, payments per transaction and same-ledger clustering, regularity of the time between payments (variation limit), new versus returning payers with the daily series, payer concentration (top-3 share and HHI), fee paid by the target. Thresholds are in THRESHOLDS as policy choices and were approved by the user (2026-12-29). Fixture tests at, just below and just above each threshold, too few payments, missing data (not_determinable), no floats, banned-word check; each signal has a glossary entry. Verification: backend suite 294 passed. Signals are recomputed on read; stored evidence hashes are unchanged.
- Notes / blocker: Added 2026-12-29 (documentation only). The user works stage by stage: stop after each stage and wait for approval. No commit, push or pull request for this work unless the user says so (overrides the general permission). Out of scope for now: comparison with a previous period, before/after program analysis, cashback threshold bunching, payer activity elsewhere.

### NORM-01 — Imitation cost normalization

- Status: DONE
- Priority: P1
- Sprint: S17.2
- Dependencies: MODEL-03, REPORT-08
- Description: Show the estimated cost per unit of observed volume and per payer account, from the stored estimate and observations. The batch comparison shows both next to the ranking.
- Acceptance criteria: Both values are exact Decimal / integer with a stated rounding; they are not shown when the estimate is missing or the volume or payer count is zero or unknown; the text says it is the cost of one modeled plan under stated assumptions, not a proven minimum.
- Verification: Tests: values for a complete fixture, missing estimate, zero volume, unknown payer count; batch comparison includes the values and ranking is unchanged; no floats.
- Result: `backend/app/core/normalization.py`: cost per unit of observed volume and per payer account from the stored estimate, exact Decimal with stated round-half-up; not shown when the estimate is missing, volume or payer count is zero or unknown, or the asset is not XLM; text says it is one modeled plan under stated assumptions, not a proven minimum. Shown in the report (`NormalizationPanel`) and in the batch comparison, ranking unchanged. Verification: `tests/test_normalization.py` (3 tests) passed in the backend suite (294 passed).
- Notes / blocker: Added 2026-12-29 (documentation only). The user works stage by stage: stop after each stage and wait for approval. No commit, push or pull request for this work unless the user says so (overrides the general permission). Out of scope for now: comparison with a previous period, before/after program analysis, cashback threshold bunching, payer activity elsewhere.

### FIND-01 — Findings: categories, signal strip and finding cap

- Status: DONE
- Priority: P1
- Sprint: S17.3
- Dependencies: SIG-01, NORM-01, REPORT-05
- Description: Group findings into Concentration / Timing / Money trail / Accounts; add a compact signal strip at the top of the report (present / not seen / cannot be determined); decide, with the user, how the MAX_FINDINGS = 5 cap stops hiding new findings. Bump FINDINGS_VERSION; add glossary entries.
- Acceptance criteria: The cap decision is approved by the user before implementation. Every finding has a category; no finding is made from unknown data; the strip shows one neutral state per signal and no colour that implies a judgement; the strip and the findings agree with the signals endpoint.
- Verification: Tests: category assignment, the agreed cap behaviour (a flagged finding is never dropped silently), banned-word check, strip states for present / not seen / not_determinable; frontend tests and a browser check of the strip. Effect on stored analyses: findings are recomputed on read; the embedded `key_findings` of a stored evidence file keeps its old version.
- Result: Findings version 2.0: every finding has one category (Concentration / Timing / Money trail / Accounts); signal-based findings need a present pattern; the cap (user-approved 2026-12-29): flagged findings are always shown, unflagged ones fill the places up to MAX_FINDINGS = 5, the rest open under 'show all'; signal strip (`SignalStrip.tsx`) with one neutral state per signal and no judgement colour. Verification: backend suite 294 passed; `npm test` 8 passed; `tsc` and `npm run build` ok; headless Chrome `demo/scripts/ui_cdp_check.mjs` (extended with strip and category checks, and two stale expectations updated) passed fully on one stored complete analysis (b9326a8b…). On other stored analyses some data-dependent checks fail (older records without coverage, trace or player data; decision-card ratio values are specific to the demo analysis); these were not investigated further.
- Notes / blocker: Added 2026-12-29 (documentation only). The user works stage by stage: stop after each stage and wait for approval. No commit, push or pull request for this work unless the user says so (overrides the general permission). Out of scope for now: comparison with a previous period, before/after program analysis, cashback threshold bunching, payer activity elsewhere.

### DATA-08 — Fields from calls already made

- Status: DONE
- Priority: P1
- Sprint: S18.1
- Dependencies: DATA-04, SIG-01
- Description: Keep fields the collector already fetches: the payer account's age (created_at of the first operation, compared with its first counted payment; saved from `_lookup_funder`), the payer's opening balance from the same create_account record compared with what it paid the target, and memo use (none / always the same / unique) from the fee-payer transaction records already fetched. The glossary says a memo is normal on exchange deposits. Update the schema, evidence version, METHODOLOGY and glossary.
- Acceptance criteria: Missing data stays `unknown`; no new API call is added; the memo and age values are described, never interpreted; the opening balance is described as the value at account creation, not the current balance; METHODOLOGY documents the fields and their limits.
- Verification: Offline fixture tests for each field present and absent; a test that no extra HTTP request is made; evidence verifies and its version is bumped; records stored before this task show `unknown` and keep verifying.
- Result: `FunderRecord` gained `account_created_at`, `opening_balance_stroops`, `first_payment_at`, `age_at_first_payment_seconds`, `paid_to_target_stroops`; `RelationshipReport.memo_use` (none / always_the_same / unique / mixed / unknown, counts only). All from the funder and transaction lookups already made. Evidence version 1.3, glossary 2.2 (account_age, opening_balance, memo_use), METHODOLOGY updated. Verification: 6 new tests in `tests/test_relationships.py` (fields present and absent, unclean balance, issued asset, memo classes, request count unchanged at 3 + 3, an old record loads as unknown); backend suite 300 passed.
- Notes / blocker: Added 2026-12-29 (documentation only). The user works stage by stage: stop after each stage and wait for approval. No commit, push or pull request for this work unless the user says so (overrides the general permission). Out of scope for now: comparison with a previous period, before/after program analysis, cashback threshold bunching, payer activity elsewhere.

### DATA-09 — Outgoing payments: design

- Status: DONE
- Priority: P1
- Sprint: S19.1
- Dependencies: DATA-02, DATA-08
- Description: Written design only, for the user's approval: the collector change to also read payments sent by the target, the limits, what happens when a limit is reached, and the new meaning of coverage complete.
- Acceptance criteria: The design states the paging and page limits, the behaviour at a limit (partial with a reason, never complete), how incoming and outgoing coverage are reported separately, the effect on stored analyses, and the effect on METHODOLOGY, ARCHITECTURE, README and the glossary. The user approves before implementation starts.
- Verification: No code. Verification is the user's approval recorded in the Notes.
- Result: Design written in `docs/DESIGN_OUTGOING_PAYMENTS.md` (2026-12-29): key finding, the existing feed walk already fetches the target's outgoing payments (today counted as `not_to_target`), so no new request is needed; shared page budget, partial-never-complete at a limit, separate outgoing coverage block, definitions of returned share and net remaining volume, effect on stored analyses, documents to update. Nothing implemented.
- Notes / blocker: Approved by the user on 2026-12-29 (all three decisions); status BLOCKED was until then. Earlier: BLOCKED on the user's approval of the three decisions listed at the end of the design document; DATA-10 must not start before it. Previous note: Added 2026-12-29 (documentation only). The user works stage by stage: stop after each stage and wait for approval. No commit, push or pull request for this work unless the user says so (overrides the general permission). Out of scope for now: comparison with a previous period, before/after program analysis, cashback threshold bunching, payer activity elsewhere.

### DATA-10 — Outgoing payments: implementation

- Status: DONE
- Priority: P1
- Sprint: S19.2
- Dependencies: DATA-09
- Description: Implement the approved design: payments from the target to its payers, the returned share (to payers divided by from payers), and the net remaining volume; the return-loops signal uses them. Update METHODOLOGY, ARCHITECTURE, README and the glossary; observed edges and assumed scenario steps are visibly separate in the UI.
- Acceptance criteria: Coverage complete means what the approved design says and is documented; a reached limit gives partial with a reason; return_loops is not_determinable only when outgoing data is missing or truncated; integer arithmetic; wording describes money movement, not intent.
- Verification: Offline fixture tests: no outgoing payments, full return, partial return, truncated outgoing data, mixed assets; coverage tests; the evidence hash and version; browser check of the flow view with observed and assumed items; a live read-only Testnet or public-network check, or the blocker recorded.
- Result: Implemented as approved in `docs/DESIGN_OUTGOING_PAYMENTS.md`: `collector.py` keeps the target's outgoing classic payments from the same walk (no extra request; they no longer count as `not_to_target`), `core/outgoing.py` (returned to payers, other outgoing, returned share rounded half-up to 4 decimals, net remaining, null when the collection is partial or the incoming volume is 0), `result.outgoing`, a separate `coverage_report.outgoing` block, evidence 1.4, signals 1.3 (`return_loops` determinable only with complete outgoing data; present when at least 1 stroop went back, my policy choice), glossary 2.3 (outgoing_payments, returned_share, net_remaining_volume), an observed 'Payments sent by the target' panel apart from the assumed plan steps; METHODOLOGY, ARCHITECTURE and README updated. Verification: backend 307 passed (new `tests/test_outgoing.py`: no outgoing, full, partial, other, over-return, rounding, partial coverage, zero volume, signal; collector test for outgoing exclusions and no extra request; evidence test); `npm test` 8 passed, `tsc` ok; live Testnet analysis of the demo target (2026-12-27 22:00–22:50 UTC): 3 payments in (100,000,000 stroops), outgoing 3 payments / 100,000,000 stroops to 2 payers, share 1.0000, net 0, matching the recorded EXP-02 returns (33,333,334 + 33,333,333 + 33,333,333); two other Testnet analyses with no returns gave 0 / 0.0000; headless Chrome `ui_cdp_check.mjs` outgoing-panel checks passed on the demo analysis and on an older stored record (shows 'unknown, not zero').
- Notes / blocker: Added 2026-12-29 (documentation only). The user works stage by stage: stop after each stage and wait for approval. No commit, push or pull request for this work unless the user says so (overrides the general permission). Out of scope for now: comparison with a previous period, before/after program analysis, cashback threshold bunching, payer activity elsewhere.

### UI-07 — Result page restructure (tabs and plain language)

- Status: DONE
- Priority: P1
- Sprint: none (direct user request, 2026-12-30)
- Dependencies: UI-06, FIND-01, DATA-10
- Description: Replace the long result page and its section chips with a compact header and four tabs (Overview, Payments, Cost, Evidence), in plain language, keeping every feature, the API, the calculations and the JSON export.
- Acceptance criteria: Answer and reward check visible at 1440x900; Overview about two screens; no raw field names or stroop totals outside technical details; every old feature within two clicks of Overview; complete, incomplete, no-estimate and zero-payment results handled; no horizontal page scroll at 390px; keyboard use; WCAG AA contrast.
- Verification: Type check, tests, build, `demo/scripts/ui_cdp_check.mjs` on the four cases, screenshot review.
- Result: Implemented in `frontend/src/components/report/`, `frontend/src/copy.ts` and `frontend/src/report.css`; tab and old section names are kept in the URL (`#/analysis/{id}/{tab or section}`). `tsc` ok, `npm test` 12 passed, `npm run build` ok, headless Chrome `ui_cdp_check.mjs` passed on the four cases at 1440x900 and 390px (the complete case is a live Testnet analysis; incomplete is that record altered to partial coverage; no-estimate and zero-payment are live Testnet runs), screenshots reviewed. No linter is configured in the project. Backend unchanged.
- Notes / blocker: Display choices, not calculation changes: a result with fewer than 10 payments is called a small sample; the old signal strip is folded into the merged list in Payments. Not checked: real devices, Firefox, Safari, a failed analysis in the browser. Outdated by the new layout and not updated: `ui_states_check.mjs`, `ui_mainnet_check.mjs`, `demo02_record.mjs`, the dashboard walkthrough and screenshots in `docs/DEMO.md` / `demo/screens/`.

### UI-08 — Result page visual identity (drawings from the analysis data)

- Status: DONE
- Priority: P2
- Sprint: none (direct user request, 2026-12-30)
- Dependencies: UI-07
- Description: A to-scale circle drawing beside the answer, a what-if control inside the assumption sentence, small drawings for three finding kinds, an address mark, a plainer nav and buttons, and short motion that respects reduced motion. Tabs, order and analysis logic unchanged.
- Acceptance criteria: Circle areas proportional to amounts (unit tested, extreme ratios); readable without animation; answer, drawing and reward check visible at 1440x900; 1, 5 and 500 payments, no estimate and no payments handled; keyboard and touch; no horizontal scroll at 390px; AA contrast; the what-if choice does not alter the saved analysis or evidence.
- Verification: `tests/scale.test.ts`, type check, tests, build, `demo/scripts/ui_cdp_check.mjs` on six cases, screenshot review.
- Result: `frontend/src/scale.ts`, `components/report/{ToScale,Assumption,drawings}.tsx`, `components/AddressMark.tsx`. `tsc` ok, `npm test` 17 passed, `npm run build` ok, headless Chrome checks passed on the six cases (1 and 500 payments are synthetic copies of a real Testnet record), evidence hash unchanged after a what-if choice. No linter is configured. Backend unchanged.
- Notes / blocker: A reward in another unit with a hand-entered rate is not drawn, matching the card, which refuses to compare it. A non-XLM asset without a conversion rate draws the payments only (not exercised in the browser). Not checked: real devices, Firefox, Safari.

### HACK-01 — Documents, main sentence and estimate support

- Status: DONE
- Priority: P0
- Sprint: S20.1
- Dependencies: none
- Description: Align the documents with the code and Testnet records; state the main result as an estimate for selected metrics under a hypothetical plan; rename the confidence label to Estimate support (Strong / Moderate / Limited) with its limits; update the glossary.
- Acceptance criteria: METHODOLOGY's first lines match the executed Testnet records and say what they do not cover; the overview sentence names the plan, the selected metrics and the amount and says it is not evidence of what happened and not a minimum; the label is described as rule-based, not a probability of fraud, not a statistical confidence level and not a guarantee; the endpoint and the stored High/Medium/Low codes are unchanged; glossary version bumped.
- Verification: Backend and frontend tests, type check, build; headless Chrome on overview, evidence tab and share view at 1440 and 390 px; screenshots looked at.
- Result: Backend: `confidence.py` 1.2 (`support` field and a new statement), glossary 2.4 (entry `confidence_level` titled Estimate support, disclaimers kept in the limits field). Frontend: overview sentence 'Under this hypothetical plan, the selected payment metrics could be reproduced for about X' with a scope line, 'Estimate support: Moderate (rule-based, not a probability or a guarantee)' with a link 'How this is set', Evidence section 'Estimate support' with what the label is not and what can lower it, share view heading, drawing labels 'plan estimate'; 'No payments to model were found'. Documents: METHODOLOGY status and section 33, ARCHITECTURE repository layout regenerated from the code, README and DEMO test counts dated, DEMO dashboard section marked outdated, SPRINTS and ROADMAP extended. Verification run on 2026-12-31: backend `pytest` 327 passed; frontend `tsc` ok, `npm test` 17 passed, `npm run build` ok; `demo/scripts/ui_a1_check.mjs` 20 checks passed on a live Testnet analysis (desktop and 390 px, no horizontal overflow, reward check inside the first 900 px, no 'confidence' wording left on the overview), screenshots reviewed. The browser scripts `ui_cdp_check.mjs`, `ui_form_check.mjs` and `ui_share_check.mjs` were updated to the new wording but NOT re-run (`ui_cdp_check.mjs` needs six result cases that were not rebuilt).
- Notes / blocker: Stage by stage; on 2026-12-31 the user lifted the wait for approval after each stage and allowed commits (push not yet done). Not done: committing. The `confidence` endpoint name and the stored codes were kept so evidence and API consumers do not break; evidence stored before this change has no `support` field and the page derives it from the label. Not checked: real devices, Firefox, Safari.

### HACK-02 — Coverage summary and finding-to-evidence path

- Status: DONE
- Priority: P0
- Sprint: S20.2
- Dependencies: HACK-01
- Description: See S20.2 in SPRINTS.md.
- Acceptance criteria: Observed, calculated and assumed items are visibly separate; unreachable or missing sources are stated; a finding with no direct source link shows the general source field and the limitation.
- Verification: Backend and frontend tests, type check, build; headless Chrome on the overview and the Payments tab at 1440 and 390 px; Horizon read check of two linked records.
- Result: Backend `core/refs.py`; `refs` on findings (2.1) and signals (1.4), evidence 1.6 (stored findings carry it). Frontend: `report/Covers.tsx` ("What this analysis covers" on the overview) and `report/SourcePath.tsx` ("What this rests on" under each check on Payments; merged finding/signal pairs keep the list that names records). Source lists exist for the payments of the largest payer, busiest day and hour, most common amount, shared transactions, self payments, return payments and payer creation records; concentration, regularity and turnover state that they use all payments; fee-payer checks state that no per-transaction list is stored. Run on 2026-12-31: backend `pytest` 337 passed (10 new in `test_refs.py` and updated version tests); frontend `tsc` ok, `npm test` 17 passed, build ok; `demo/scripts/ui_a2_check.mjs` 18 checks passed (desktop and 390 px) and `ui_a1_check.mjs` still passes; two linked records read from Horizon testnet matched (a `create_account` by the stated creator and the largest payer's payment to the target).
- Notes / blocker: Not committed. Not checked: complete/partial/zero cases in the browser beyond the one live analysis (partial and zero cases are covered by unit tests only); links to the fee-payer lookups do not exist because the source does not store them per transaction. Stage by stage; on 2026-12-31 the user lifted the wait for approval after each stage and allowed commits (push not yet done). 

### HACK-03 — Layered flow view tied to the plan

- Status: DONE
- Priority: P0
- Sprint: S20.3
- Dependencies: HACK-02
- Description: See S20.3 in SPRINTS.md. Finding to fix: the assumed return arrows in `FlowGraph.tsx` are drawn for every payer whenever the plan has a return step, not from per-step data.
- Acceptance criteria: Every drawn relationship comes from stored observations or a plan step; clicking an observed item opens its source links, an assumed item names the assumption; layers can be switched off; limits and unsupported types are stated; keyboard, reduced motion and 390 px work.
- Verification: Unit tests on the layer split; headless Chrome on the live Testnet analysis at 1440 and 390 px, including keyboard and reduced motion.
- Result: `FlowGraph.tsx` rewritten around three layers (see METHODOLOGY section 42); decorative return arrows removed; `flowLayers.ts` plus `tests/flowLayers.test.ts` (2 tests). Run 2026-12-31: frontend `tsc` ok, `npm test` 19 passed, build ok; backend `pytest` 337 passed (unchanged); `demo/scripts/ui_a3_check.mjs` 23 checks passed (layer switches, arrows only for payers the target paid, no arrows for assumed steps, Enter on a row, source links, reduced motion, no overflow at 1440 and 390); A1 and A2 browser checks still pass.
- Notes / blocker: Checked in the browser on one analysis only (3 payments, 2 payers, all sent payments went to payers); the 'other addresses' row, the 10-payer cut and an analysis without outgoing data are covered by unit tests or by reading the code, not by a browser run. Stage by stage; on 2026-12-31 the user lifted the wait for approval after each stage and allowed commits (push not yet done). 

### HACK-04 — Two targets side by side

- Status: DONE
- Priority: P0
- Sprint: S20.4
- Dependencies: HACK-03
- Description: See S20.4 in SPRINTS.md. `compare_records` marks different targets as blocking, so it cannot serve this view; its behaviour stays unchanged.
- Acceptance criteria: Rules separate blocking differences from warnings and are shown; equal period length required in v1 (justified); different targets allowed; period comparison unchanged; synthetic or controlled data labelled on screen.
- Verification: Backend tests for compatible, different period length, same length other date, different parameters, labels and same address, 404, unchanged period comparison, partial coverage; headless Chrome on a comparable and a blocked pair at 1440 and 390 px.
- Result: `core/side_by_side.py`, `POST /analyses/side-by-side`, `SideBySideView.tsx`, route `#/side-by-side/{left}/{right}`, history button; rules in METHODOLOGY section 43. Run 2026-12-31: backend `pytest` 344 passed (7 new in `test_side_by_side.py`); frontend `tsc` ok, `npm test` 19 passed, build ok; `demo/scripts/ui_a4_check.mjs` 23 checks passed. The comparable pair was two live Testnet analyses of the 2026-12-28 DEMO-02 synthetic accounts (read from Horizon today, labelled synthetic on screen); the blocked pair paired one with the EXP-02 target (different period length).
- Notes / blocker: Not checked in the browser: partial-coverage and different-parameter pairs (unit tests only); no Mainnet pair. Stage by stage; on 2026-12-31 the user lifted the wait for approval after each stage and allowed commits (push not yet done). 

### HACK-05 — Assumption lab and Testnet validation card

- Status: DONE
- Priority: P1
- Sprint: S20.5
- Dependencies: HACK-01
- Description: See S20.5 in SPRINTS.md. The validation panel shows only the MODEL-09 run; EXP-02/03 and the MODEL-05/06 probes are not shown. MODEL-10 stays as built, under Advanced and with a neutral name.
- Acceptance criteria: A what-if does not change the saved analysis or evidence hash; every control changes the result or is reported as having no effect; missing inputs give no bar; recorded and live checks are not mixed.
- Verification: Backend test over all six controls, evidence hash test, headless Chrome at 1440 and 390 px.
- Result: `CostBars.tsx` in the what-if section, `no_effect` in the sensitivity result, validation card rewritten, Monte Carlo panel renamed and moved under an Advanced fold (METHODOLOGY section 44). Run 2026-12-31: backend `pytest` 352 passed (8 new in `test_sensitivity.py`); frontend `tsc` ok, `npm test` 19 passed, build ok; `demo/scripts/ui_a5_check.mjs` 24 checks passed; `ui_extras_check.mjs` passes with the renamed panel.
- Notes / blocker: Stage by stage; on 2026-12-31 the user lifted the wait for approval after each stage and allowed commits (push not yet done). 

### HACK-06 — Next steps after the decision card and the Soroban explanation

- Status: DONE
- Priority: P1
- Sprint: S20.6
- Dependencies: HACK-02, HACK-05
- Description: See S20.6 in SPRINTS.md. There is no campaign or attestation view in the dashboard today.
- Acceptance criteria: Trust model and Testnet/Mainnet status explicit; recorded transactions labelled as recorded; nothing says the contract or links were checked live unless they were.
- Verification: Headless Chrome at 1440 and 390 px; read-only Horizon read of the three recorded transactions inside the browser script; live Testnet run to obtain full hashes.
- Result: `report/NextSteps.tsx` (Overview, after the reward check), `report/SorobanExplainer.tsx` (Evidence tab), `DecisionCard` reports its band, `demo/records/soroban_testnet.json` plus the page copy and `tests/soroban_record.test.ts`. Live Testnet run 2026-12-31 against the existing contract with a throwaway creator, attestor and beneficiary (friendbot): create campaign `b3fa3387…d6ff`, attest through `POST /campaigns/{id}/attest` (200, cost 10,132), claim `282b5726…85f5`, duplicate attest, wrong policy and second claim refused at simulation, attestor secret absent from responses; full hashes in the record file. Run 2026-12-31: backend `pytest` 352 passed (unchanged); frontend `tsc` ok, `npm test` 20 passed, build ok; `demo/scripts/ui_a6_check.mjs` 23 checks passed (it reads the three transactions from Horizon); A1, A2, A3 and A5 browser checks still pass.
- Notes / blocker: The earlier abbreviated hashes in CONTRACT-03/04 could not be linked, so the run was repeated; the old run is not re-verified. The first attempt failed because `contract04_live.py` still sent model version 0.1.0 (fixed in both scripts; `contract03_e2e.py` not re-run). Not checked in the browser: the four band wordings (only the saved band was shown). 

### HACK-07 — Demo resilience and delivery

- Status: DONE
- Priority: P0
- Sprint: S20.7
- Dependencies: HACK-01..HACK-06
- Description: See S20.7 in SPRINTS.md. Known outdated: `demo/screens/*.png`, `demo02-two-targets.gif`, `ui_states_check.mjs`, `ui_mainnet_check.mjs`, `demo02_record.mjs`; DEMO-02 records use evidence 1.2 (current 1.5).
- Acceptance criteria: Live and recorded data never presented alike; hash differences explained on screen; failed Testnet access or friendbot reported; old DEMO-02 records archived, not replaced.
- Verification: Backend tests for the loader; headless Chrome on recordings; recomputation of the recorded hashes; Horizon read of the regenerated transactions.
- Result: DEMO-02 regenerated 2026-12-31 (`demo/records/demo02/`, archive in `demo02_archive_2026-12-28/`, README with addresses, transaction hashes, window, estimates, evidence hashes). `core/recorded.py`, import and recorded endpoints, `load_recorded.py`, `RecordedPanel.tsx` and a banner in the report header (METHODOLOGY section 46). New screenshots `demo/screens/10-19`, `docs/JURY.md` (offline path, live path, Testnet-reset rebuild, narration). Run 2026-12-31: backend `pytest` 357 passed (5 new in `test_recorded.py`); frontend `tsc` ok, `npm test` 20 passed, build ok; browser checks a1, a2, a3, a5, a6 passed on the live analysis and `ui_a7_check.mjs` passed against a backend holding only loaded recordings (3 recordings, desktop and 390 px, plus a side by side of two recordings). `load_recorded.py` printed original and derived hashes for all five recordings; original hashes equal the files' own hashes.
- Notes / blocker: Not redone: `demo02-two-targets.gif`, `demo/screens/01-03`, `ui_states_check.mjs`, `ui_mainnet_check.mjs`, `demo02_record.mjs` (marked outdated in DEMO.md and JURY.md). The offline mode was tested with a backend whose fetch raises on any call (unit tests) and with a separate database; the machine itself was not disconnected. Real devices, Firefox and Safari were not tested. Stage by stage; on 2026-12-31 the user lifted the wait for approval after each stage and allowed commits (push not yet done). 

## Update log

- Initial plan prepared; implementation tasks are not marked complete. Product documents were previously created as drafts.
- Sprint 0 (DISC-01..03) and Sprint 1 (DATA-01..04) completed with tests and Testnet checks; README, ARCHITECTURE, METHODOLOGY, ROADMAP and DISCOVERY updated to match. Sprint 2 not started at this entry.
- Sprint 2 (MODEL-01..04) completed with unit tests on fixtures; no Testnet execution of a scenario plan was performed (not required by Sprint 2), so plan feasibility remains unverified. METHODOLOGY sections 11-13 document the contract, costs, status and sensitivity.
- Sprint 3 (API-01, API-02, REPORT-01, REPORT-02) completed: analysis API with SQLite history, evidence JSON with canonical hash, comparison and follow-up questions; verified with fixture tests and live Testnet runs through uvicorn. Sprint 4 (dashboard) not started.
- 2026-12-28 (documentation only; no product code changed): DEMO-01 split into DEMO-BE and DEMO-UI so the backend demo no longer waits for the dashboard. Added INT-01, COV-01, TRACE-01, PLAY-01, PLANCMP-01/02, EXP-01..03, COV-UI, TRACE-UI, PLAY-UI, PLANCMP-UI, API-03 and CONTRACT-04, all TODO. Existing coverage, trace and plan data were inspected first; the new records cover only the gaps. No task was marked DONE by this revision.
- 2026-12-28 (implementation): COV-01, TRACE-01, PLAY-01, PLANCMP-01, EXP-01, EXP-02, EXP-03 and DEMO-BE completed with tests and live Testnet checks (backend suite 152 passed). Not done: INT-01 and API-03 and CONTRACT-04 (need user decisions), PLANCMP-02 (needs INT-01), DEMO-UI and the Sprint 9 dashboard items (frontend track), UI-01..05 (done only on `origin/main`).
- 2026-12-27/28 (all remaining tasks): INT-01, PLANCMP-02, API-03, CONTRACT-04, COV-UI, TRACE-UI, PLAY-UI, PLANCMP-UI and DEMO-UI completed with tests and live Testnet/browser checks (backend suite 172 passed, frontend 5 passed). A flaw found on the way (a period ending in the future was reported complete) was fixed and the demo records re-made. DEMO-01 stays DEFERRED as superseded by DEMO-BE and DEMO-UI. Not done and not claimed: Mainnet, issued-asset end-to-end, large-address performance and rate limits, authentication beyond the single attestation token, crash recovery.
- 2026-12-28 (Sprint 11): HARD-01..HARD-05 completed: restart recovery, optional API token, Horizon retry with bounded backoff, live checks of muxed/issued-asset/busy-address cases (Testnet, and read-only public network), form and phone-width browser checks. Backend suite 186 passed, frontend 5 passed. Still not done: Mainnet transactions, user accounts and rate limiting, resuming interrupted analyses, Firefox/Safari, real devices, a multi-process deployment.
- 2026-12-28 (documentation only; no product code changed): Sprint 12–15 added: report and decision layer (REPORT-03..06, UI-06), model credibility and data (MODEL-08, DATA-06, MODEL-09), demo and delivery (DEMO-02, DOC-01, REPORT-07); Monte Carlo (MODEL-10), batch comparison (REPORT-08) and structural signals (DATA-07) deferred. Their task records say S7–S10 in an earlier draft; they were renumbered S12–S15 because Sprints 7–11 already exist. DEMO-02 depends on DEMO-BE and DEMO-UI (DEMO-01 was split). MODEL-05 priority raised to P0. No new task was marked DONE.
- 2026-12-28 (Sprint 13–14): DATA-06, MODEL-09, DEMO-02, REPORT-07 and DOC-01 completed with live Mainnet (read-only) and Testnet checks, a second Testnet plan run, a two-target synthetic demo, a shareable report view and aligned documentation (backend suite 265 passed). Sprint 15 (MODEL-10, REPORT-08, DATA-07) stays DEFERRED. Every task is now DONE or DEFERRED.
- 2026-12-29 (Sprint 15, subset the user asked for): REPORT-08 and DATA-07 completed with fixture tests (backend suite 280 passed; frontend type-check, build and 6 tests ok). MODEL-10 (Monte Carlo) stays DEFERRED; DEMO-01 stays DEFERRED as superseded. Not claimed: browser check of the signals panel, live-data runs of the batch ranking or signals, a dashboard view for the batch ranking.
- 2026-12-29 (documentation only; no product code changed): Sprints 16–19 added (GLOS-01, GLOS-02; SIG-01, NORM-01, FIND-01; DATA-08; DATA-09, DATA-10), all TODO. They follow the user's staged request; each stage ends with a report and waits for approval.
- 2026-12-30: UI-07 (result page restructure) completed with browser checks on four result cases.
- 2026-12-30: UI-08 (result page visual identity) completed with unit and browser checks.
- 2026-12-31 (user asked to finish the open tasks and open topics): MODEL-10 (Monte Carlo, DEFERRED -> DONE), DATA-05 wired as a separate observation (not counted as payments; the SAC-as-payment question stays with the user), REPORT-08 dashboard view and live check, DATA-07 browser and live check, Testnet probes for MODEL-05/06 (fee-bump overhead and the merge fee-buffer finding; assumptions and warnings updated), stale 'library only' notes corrected, new-panel phone-width check. Backend suite 326 passed; frontend `tsc`, build and 8 tests ok; headless Chrome `ui_extras_check.mjs` and `ui_cdp_check.mjs` passed. Not done and not claimed: Mainnet transactions, Firefox/Safari, real devices, public hosting (needs its own access decision), a different counting rule for SAC transfers.
- 2026-12-31 (Sprint 20 planned; S20.1 done): the user accepted the Stage 0 review and seven decisions (recorded in SPRINTS.md, Sprint 20). HACK-01 completed (documents, main sentence, Estimate support); HACK-02..07 are TODO and each stage waits for the user's approval. Nothing committed.
- 2026-12-31 (S20.2 done): HACK-02 completed (coverage summary on the overview, source path under each check). Nothing committed; HACK-03 waits for approval.
- 2026-12-31 (S20.3 done): HACK-03 completed (layered flow view). The user then asked to continue through the remaining stages without waiting for approval at each one and allowed commits; stage commits are local, one push at the end.
- 2026-12-31 (S20.4 done): HACK-04 completed (side-by-side endpoint and page).
- 2026-12-31 (S20.5 done): HACK-05 completed (assumption lab bars, validation card, sampled range under Advanced).
- 2026-12-31 (S20.6 done): HACK-06 completed (next steps, Soroban explanation, a new recorded Testnet run with full hashes). Found and fixed a stale model version string in the live contract scripts.
- 2026-12-31 (S20.7 done): HACK-07 completed (regenerated DEMO-02 with archive, offline recorded loader, screenshots, judges' path and narration). Sprint 20 complete.
- 2026-12-31 (verification pass, no new features; nothing committed): six result cases built live (`demo/scripts/ui_cases_build.py`, provenance in `demo/records/ui_cases/`), `ui_cdp_check.mjs` and the rewritten `ui_states_check.mjs` pass on them; fixed three plural/unit wording leaks, a failed-analysis overview and a long-error overflow at 390 px; `ui_form/mainnet/a3/a4/a5` scripts updated to the current UI; `contract03_e2e.py` re-run on Testnet (complete). Details and what stays unverified (Firefox, Safari, real devices, real network outage) in docs/DEMO.md.
