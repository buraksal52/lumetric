# Lumetric — Calculation Methodology

Status (updated 2026-12-31): Section 2 (observations) is implemented and tested on Testnet data; the scenario, cost, status and sensitivity parts (sections 3–6, 11–13) are implemented and unit-tested on fixtures; evidence output (sections 7, 14) and comparison/questions (section 15) are implemented. Testnet execution: specific, controlled examples of the controlled-target plan were executed on Stellar Testnet and compared with the model's expected operation counts and fees (EXP-02/03 on 2026-12-27, MODEL-09 on 2026-12-28; sections 36 and 40, `EXPERIMENT.md`); one sponsored-fee and one new-account probe were also run (section 40). That covers only the conditions listed there: native asset, one operation per transaction, a base fee of 100 stroops, throwaway accounts. It does not validate other plans or conditions, issued assets, fee surges, scale, or Mainnet, and it is not evidence of a minimum cost. The opportunity-cost component cannot be observed on chain.

## 1. Question

For supported payment metrics observed at a Stellar address during a selected period, what is the estimated cost of a defined imitation plan that meets those summary metrics?

The analysis starts with historical activity. The first version models matching selected aggregate metrics, not reproducing the exact historical addresses, timestamps, or transaction sequence. It evaluates one defined plan. An estimate is neither a proven global minimum across all attacks nor proof that the target actually produced fake activity.

## 2. Inputs and observations

Inputs: network, target address, UTC start and end, asset, and scenario parameters. The time range is `[start, end)`. The initial data path covers classic payments to the target; issued assets are identified by code and issuer.

When collection succeeds with sufficient coverage, derive:

- `payment_count`: count of valid, deduplicated payment operations.
- `unique_payers`: number of distinct payer addresses, not people.
- `volume`: sum of those payment amounts in the selected asset.
- Daily payment count, volume, and daily distinct payers.
- Available transaction fees, fee payers, and funder relationships; record unknowns separately.

Do not count a transaction fee repeatedly because it has several operations. Do not use the sum of daily distinct address counts as the distinct count for the whole period. Exclude failed transactions, other assets, and out-of-period records. Mark source failures, pagination limits, and incomplete coverage in data quality.

## 3. First scenario: controlled target

Assume the actor controls the paying accounts and the target or the return of funds reaching it. Specify account availability, asset setup, funding, payments, and necessary return steps. The plan must state how it meets the selected metrics; its feasibility under protocol constraints must be tested.

- **Observation:** a payment from account A to the target appears in the collected records.
- **Assumption:** the target is controlled by the actor and funds can be recovered.
- **Derived result:** the estimated cost under that assumption and a defined transaction plan.

An unobserved return must not be drawn as a historical fact. One working Testnet example does not establish feasibility under all conditions or prove a minimum.

## 4. Cost components

```text
estimated scenario cost = non-recoverable transaction and setup fees
                        + other non-recoverable expenditure
                        + opportunity cost of locked capital
                        + justified external-service / account-acquisition cost
```

Do not double-count expenses. Calculate required fees from the scenario's funding, payment, return, and setup plan. Observed historical fees are separate and are not automatically the cost of an alternative plan.

Recoverable principal is not an outright expense. A simplified opportunity-cost model is:

```text
locked amount × annual rate × locked days / 365
```

Locked amount, rate, and duration are explicit inputs. If different amounts are locked for different durations, calculate the periods separately. Daily volume is not automatically the capital required.

If account-acquisition cost is unknown, zero may be displayed as a scenario assumption; it does not prove real cost is zero. A shared funder does not prove one person, separate funders do not prove different people, and a cluster count is not automatically a mandatory identity cost.

## 5. Illustrative calculation

Assume a plan yields the following numbers. They are not real Stellar fees or a verified attack:

| Component | Example |
| --- | ---: |
| Non-recoverable transaction/setup fees | USD 7 equivalent |
| Other non-recoverable expenditure | USD 5 equivalent |
| Capital opportunity cost | USD 2 equivalent |
| External-service cost | USD 0 equivalent |
| **Estimated total** | **USD 14 equivalent** |

If observed volume is USD 10,000 equivalent, the result is: “The estimated cost of this plan to reproduce the selected metrics is USD 14 equivalent under the stated assumptions.” Volume is an observation; cost is a scenario result. Feasibility must be validated separately.

## 6. Sensitivity and grant comparison

Recalculate the same scenario and data version with changed parameters. Record changed and unchanged inputs, the prior result, and the new result. A parameter variation does not validate a separate attack scenario.

The grant ratio is `scenario estimate / positive grant amount` (the report presents it in the decision card, section 31). Both must use the same unit. For different assets, record the conversion rate, timestamp and source, or that it was entered manually. This ratio is not a fraud probability, certain profit, or safety score.

## 7. Evidence, versions, and status

Record target, network, period, asset, source, ledger/data coverage, transaction and operation references, missing fields, scenario name/version, assumptions, conversion data, rounding, intermediate calculations, and result. Keep observed data and assumptions separate.

Distinguish complete data with a model estimate, partial/missing data, failed analysis, and a plan with a particular Testnet example executed. A hash of canonically serialized evidence supports integrity; it does not establish correctness or completeness. Reproduction also requires the input snapshot or accessible source records.

## 8. Validation

- The same input snapshot, scenario version, and parameters give the same result.
- With other inputs fixed, higher fees or greater locked capital/duration do not reduce the relevant cost.
- A transaction fee is not duplicated across operations.
- Period, asset, issuer, and successful-transaction filters work correctly.
- Missing critical data affects result status; an unknown funder is not an independent person.
- Compare each step and fee of the Testnet plan with its records; limit conclusions to tested conditions.
- Period comparisons expose differences in metric, coverage, version, parameter, and conversion rate.

## 9. Open technical questions

Data-access limits for large histories; reliable fee-bump and fee-payer identification; funder records; interpretation of contract events; and actual Testnet plan, reserve, and setup costs require implementation and verification.

## 10. Implementation notes for observations (Sprint 1)

- `payment_count`, `volume` and `unique_payers` are computed from collected, deduplicated, successful `payment` operations to the target in the selected asset; amounts are integer stroops (7 decimals), days are UTC calendar days, and period-wide distinct payers come from the set over the whole period.
- Payments where the payer is the target (self-payments) are included in the counts and reported separately; whether to exclude them is an open methodology decision, not yet taken.
- Fees are taken once per transaction. A funder is "observed" only when the account's first operation is `create_account`; otherwise it is unknown.
- Fields kept from calls already made (DATA-08, evidence 1.3, glossary 2.2; no new request): for each payer whose creation record was read, `account_created_at` and `opening_balance_stroops` (the `starting_balance` of its `create_account` operation: the value at creation, not the current balance), `first_payment_at`, `age_at_first_payment_seconds` (first counted payment minus creation) and `paid_to_target_stroops` (its counted volume to the target, native asset only, so it can be read beside the opening balance). A payer whose first operation is not `create_account`, whose lookup failed or was skipped, or whose balance is not a clean amount keeps `unknown` (None). `memo_use` comes from the transaction records already fetched for fees: `none`, `always_the_same`, `unique`, `mixed` or `unknown` (a record without a memo type, no looked-up transaction, or a single memoed transaction cannot be classified); only counts are stored, never memo text. Limits: only looked-up payers and transactions are covered (the lookup limits apply), a memo is normal on exchange deposits, and none of these values is read as intent, ownership or a verdict. Records stored before this change show `unknown`.

## 11. Controlled-target plan contract (`controlled_target` v0.1.0, MODEL-01)

Code: `backend/app/core/scenarios/controlled_target.py`. Input: observed `payment_count` (P), `unique_payers` (N), `volume` (V, stroops) and asset; parameters `payers_needing_trustline` (issued assets only), `lock_days`, `consolidate_at_end`. Missing parameters are listed in `missing_parameters` and never defaulted. No costs are computed in this version of the contract.

Steps (all assumed, none observed): (1) trustline setup for payers lacking one (issued assets); (2) funding: N transfers, each payer receiving a float equal to its largest payment; (3) P payments payer to target, amounts `V // P` with the remainder as +1 stroop on the first payments, payer `i mod N`; (4) P returns target to payer, assuming each payment is returned before the payer's next one; (5) optional consolidation: N transfers of the floats back to the funder. Operation count = trustlines + N + P + P + N (consolidation on). Locked capital = sum of the floats (recoverable principal, not an expense).

Reproduced: P, N and V exactly. Not reproduced: timestamps, daily shape, amount distribution, payer identities. Assumed: actor controls target and payers, payers hold fee/reserve XLM, funds can be returned in the asset. Out of scope here: new-account creation/reserves, sponsored fees, third-party targets.

Small example (not real data): P = 3, N = 2, V = 10.0000000 XLM → amounts 3.3333334, 3.3333333, 3.3333333; payer 0 pays amounts 1 and 3, payer 1 pays amount 2; floats 3.3333334 + 3.3333333 = 6.6666667 XLM locked; operations 2 funding + 3 payments + 3 returns + 2 consolidation = 10.

Feasibility checklist (status at this version): per-operation fees, batching and the 100-operation limit under real rules: unverified; issued-asset flags (authorization, clawback, trustline limits): unverified for issued assets, not applicable for native; rate limits/throughput: unverified; payer and target availability/reserves: assumed; plan executed on Testnet: unverified. One working Testnet execution would still not prove a minimum.

## 12. Cost components implementation (MODEL-02)

Code: `backend/app/core/costs.py` (`compute_costs`). Cost unit is XLM stroops (1 XLM = 10^7 stroops).

- `transaction_fees` = plan total operations × `base_fee_stroops_per_operation`. Principal moved by funding/returns is not a fee. Surge pricing, Soroban resource fees and failed attempts are not modeled.
- `other_nonrecoverable` and `external_service`: user-supplied; if not given, zero is used as a disclosed assumption (`assumed_zero`, warning), never as a fact.
- `capital_opportunity_cost` = locked capital × annual rate × lock days / 365; for an issued asset multiplied by an explicit `xlm_per_asset_unit` conversion carrying origin, source and timestamp (a manual rate triggers a warning). The locked principal itself is recoverable and is not an expense.
- Rounding: each component is exact in Decimal and rounded once, half-up, to a whole stroop; the total is the sum of the rounded components. Intermediate exact values are returned.
- Missing critical inputs (`base_fee_stroops_per_operation`, `annual_opportunity_rate`, `lock_days`, `conversion` for issued assets when capital is locked) leave the component and total as `None`; they are never defaulted.

Worked fixture (the section 11 example): 10 operations × 100 stroops = 1000; locked 66,666,667 stroops × 0.05 × 7 / 365 = 63,926.94… → 63,927; total 64,927 stroops = 0.0064927 XLM (other and external assumed 0). These are illustrative numbers, not a market estimate.

## 13. Result status and sensitivity (MODEL-03, MODEL-04)

Code: `backend/app/core/scenarios/result.py`, `backend/app/core/sensitivity.py`.

- Result status: `complete` (all critical parameters present and data coverage complete), `partial_data` (parameters present, observations from partial collection; total shown but flagged), `missing_inputs` (no total reported). Failed data collection is refused. Critical parameters today: `lock_days`, `base_fee_stroops_per_operation`, `annual_opportunity_rate`, and for issued assets `payers_needing_trustline` and `conversion`. `complete` is a model estimate with `feasibility_validated = false`; it is never a proven minimum.
- Sensitivity (`run_sensitivity`): recalculates with changed parameters over the same observations, data coverage and scenario version, and returns a separate result with changed (before/after), unchanged inputs and the delta against the original; the original is immutable and untouched. Unknown parameters and invalid values are rejected; no-op changes are reported as such; a delta is not computed when either side has missing inputs. A variation is not a validation of another attack scenario.

## 14. Evidence file (REPORT-01)

Endpoint `GET /analyses/{id}/evidence` (404 unknown analysis, 409 while queued/collecting/analyzing); code `backend/app/core/evidence.py`. The document (`evidence_version` 1.0) is built only from the stored analysis record (no clock or network), so identical records give identical output. Sections: `input` (network, target, `[start,end)`, asset, scenario and cost parameters), `source` (Horizon base URL, collection time, pages, coverage, partial reasons, unsupported types, transaction URL template), `observed` (measurements, excluded counts, every counted operation id with transaction hash, payer, amount in stroops and operation URL), `relationships`, `scenario` (name, version, status, parameters, plan, assumptions, intermediate calculations, rounding, result, conversion), `unknown_fields`, `incomplete_reasons`, `warnings`, `limitations`, `versions`, `integrity`.

Canonical serialization: UTF-8 JSON, keys sorted, separators `,` and `:`, `ensure_ascii=false`, NaN/Infinity forbidden, floats rejected (money is integer stroops; Decimal parameters are strings). Hash: SHA-256 over the canonical bytes of the document without its `integrity` block, hex-encoded in `integrity.hash`.

The hash only detects changes to the file. It does not prove the data are true or complete, and replaying the analysis needs access to the source records (the operation URLs resolve on the named Horizon instance, and Testnet is reset periodically). The ledger range is not captured and is listed under `unknown_fields`. A failed or partial analysis still yields evidence that says so, with the sections it lacks set to null.

## 15. Comparison and follow-up questions (REPORT-02)

`POST /analyses/compare` (`left_id`, `right_id`; code `backend/app/core/comparison.py`) lists differences and issues with codes. Observations are comparable only when both analyses finished with complete data, and share network, target and asset; estimates are additionally comparable only when scenario name/version, parameters (including conversion rate and origin) and period length match, and both have a complete estimate. Overlapping periods, differing result status or coverage, and partial analyses are reported. Differences are descriptive; a change between periods is not evidence of manipulation.

`GET /analyses/{id}/questions` (`backend/app/core/questions.py`) returns template questions, each with the observation and the result fields it rests on. A question is produced only when its observation is known: payer-count/concentration (needs payments), self-payments, a shared observed funder, a single fee payer across several payers, and data-completeness or unknown-funder requests when data are missing. Unknown relationships never yield a claim about them; wording avoids accusations and reminds that an address is not a person and that a shared funder or different fee payer does not show common control.

## 16. Sponsored-fee scenario (`sponsored_fee` v0.1.0, MODEL-05)

Code: `backend/app/core/scenarios/sponsored_fee.py` (library only; no API endpoint). It evaluates the controlled-target plan and then splits the cost: `sponsor_borne_fees_stroops` (the `transaction_fees` component, paid by a third party), `actor_cost_stroops` (total minus those fees) and `cost_without_sponsor_stroops` (the alternative if no sponsor is available, equal to the controlled-target total). Sponsorship moves who pays; the fees remain a cost to the sponsor.

`sponsor_access` is an input: `None` (missing: no actor cost is reported, status `missing_inputs`), `True` or `False`. Prerequisites are listed with a status that is never "verified": a sponsor exists, holds XLM and agrees; the sponsor authorizes each fee-bump; any price the sponsor charges (enter it as `external_service_stroops`). `validation_status` is always `unvalidated`; no sponsor was contacted and no sponsored transaction was executed. Reserve sponsorship is not modeled.

## 17. New-account scenario (`new_account` v0.1.0, MODEL-06)

Code: `backend/app/core/scenarios/new_account.py` (library only). The actor creates each of the N payer accounts (`create_account`, N operations), then runs the controlled-target steps. For issued assets every new payer needs a trustline (N operations). Minimum balance per account = (2 + subentries) × base reserve, with one subentry per trustline (protocol rule, `protocol_unverified`). The base reserve is a required parameter, never defaulted; Horizon showed 5,000,000 stroops (0.5 XLM) in Testnet ledger 6477208 on 2026-12-28, but it is a network setting that can change.

Recoverable vs non-recoverable: with `merge_at_end` (default; requires `consolidate_at_end`; issued assets add N trustline removals) the reserve returns through N `account_merge` operations, so only its opportunity cost (`reserve_opportunity_cost` = reserve × annual rate × lock days / 365, native XLM) is an expense. Without merge the whole locked reserve is `reserve_nonrecoverable` (unrecovered by this plan, not destroyed). Fees of new payers sit in the fee component; no extra fee buffer is added. Example (not real data): P=3, N=2, native, reserve 0.5 XLM → 20,000,000 stroops locked; with merge, 7 days at 5% costs 19,178 stroops; operations 14. Missing base reserve, rate or lock days → `missing_inputs`, no total. Account creation, merge preconditions and sequence numbers were not exercised on Testnet.

## 18. Third-party target scenario (`third_party_target` v0.1.0, MODEL-07)

Code: `backend/app/core/scenarios/third_party_target.py` (library only). The actor controls the payers but not the target. Plan: trustlines (issued assets, parameter), N fundings of exactly each payer's payment total, P payments. No returns, no consolidation, no recoverable float, so no capital opportunity cost. Operations = trustlines + N + P.

The transferred volume is an expense: `unrecovered_transfers` = V × (1 − `recovered_fraction`), converted to XLM with the explicit manual or sourced rate for issued assets. `recovered_fraction` is the only recovery route modeled; if omitted, zero is a disclosed assumption (`recovered_fraction_assumed_zero`). Example (not real data): native, P=3, N=2, V=10 XLM → 5 operations × 100 stroops = 500, plus 100,000,000 spent; total 100,000,500 stroops. Whether the target accepts the payments, and what its owner does with the money, are unverified and outside the model. Not wired to the API or evidence.

## 19. SAC transfer adapter (DATA-05)

Code: `backend/app/stellar/sac_transfers.py` (`sac_transfers_from_operation`). Supported scope: Horizon `invoke_host_function` operations with `asset_balance_changes` entries of `type: transfer` (Stellar Asset Contract transfers of classic assets), as verified in DISC-03. Each entry becomes a `SacTransfer` with sender/recipient that may be `G…` accounts or `C…` contracts. Everything else (other operation types, `invoke_host_function` without balance changes, other change types, malformed entries) is returned in `unsupported` with a reason. Custom token contracts, arbitrary contract events, other contract activity and x402 are not supported and not claimed.

SAC transfers are kept separate from `PaymentOperation` and are not counted in payment count, payers or volume; counting them is a metric decision for the user (not taken). The collector does not call the adapter. Testnet reference: op `27807263246921729` (https://horizon-testnet.stellar.org/operations/27807263246921729), 3.0000000 USDC from contract `CBX657PJ…POMEH` to `GAWLAXVX…Y5DQ`, saved as a fixture. A live sample of the latest 200 Testnet operations (2026-12-28) had 156 `invoke_host_function` ops; 106 had no `asset_balance_changes` (reported unsupported), 69 transfers parsed from the rest, only change type seen: `transfer`.

## 20. Comparison and validation rules (implemented; see sections 24–26)

- Plan comparison (PLANCMP-01): only results with status `complete` (or explicitly flagged `partial_data`) and the same observation, unit and cost meaning are ranked. A `missing_inputs` plan has no cost and is excluded from ranking. The sponsored-fee result splits actor cost and sponsor-borne fees, so it is compared on total cost without sponsor or flagged as not directly comparable. "Lowest among compared plans" is a statement about those plans only.
- Testnet experiment (EXP-01..03): expected operation count and fees are recorded before execution; after execution observed `fee_charged` and operation counts are compared with them and every difference is explained or marked unexplained. The result is valid for that example on Testnet only; it does not give a minimum cost and does not transfer to Mainnet fees.
- Fee comparison caveat (TRACE-01): fees observed on the target's incoming transactions and fees estimated for the whole plan cover different operations and are shown separately.

## 21. Coverage report as built (COV-01)

Code: `backend/app/core/coverage.py` (`build_coverage_report`), stored as `result.coverage_report` and copied into the evidence JSON as `coverage_report`. Observed collection facts only. It reports: status and reasons; the exact meaning of "complete" (the walk reached the period start or the end of the feed without a source error or page cap; only classic payments to the target are collected); the requested period; the examined window (newest and oldest record of any type seen, and why the walk stopped: `reached_period_start`, `feed_exhausted`, `page_cap`, `source_error`); pagination (pages, records, page limit, page cap); relationship lookup limits; structured errors; the ledger range; known/unknown funder and fee-payer counts; unknown and unsupported fields.

### Payments sent by the target (DATA-10)

Code: `backend/app/core/outgoing.py`, collection in `collector.py`, stored as `result.outgoing` and copied into the evidence JSON as `outgoing` (evidence 1.4, glossary 2.3, signals 1.3). The same feed walk that collects incoming payments also sees the payments the target sends; they are kept (no extra request, same page budget) when the operation is a classic `payment` from the target to another account, in a successful transaction, inside the period and in the requested asset. Failed transactions and other assets are counted under `excluded`; self-payments stay incoming records.

Definitions (integer stroops; exact Decimal for the share, rounded half-up to four decimals): `returned_to_payers` = outgoing payments whose recipient is an observed payer address of the period; `other_outgoing` = the rest; `returned_share` = `returned_to_payers` / counted incoming volume; `net_remaining` = incoming volume − `returned_to_payers` (negative when more was returned than received in the period). Payments returned after the period are not counted.

Coverage: "complete" now means the walk reached the period start or the end of the feed with no source error or page cap, for classic payments in both directions; incoming and outgoing are reported separately (`coverage_report.outgoing`). When the walk stops early the outgoing status is `partial` with the reason, and no outgoing total, share or net value is stated (they are null, not zero). Not counted in either direction: path payments, claimable balances, account merges, contract transfers. Records stored before this change have no `outgoing`; it is unknown (not zero) and `return_loops` stays `not_determinable` until a new analysis is run.

`return_loops` signal: determinable only with complete outgoing data; the pattern is marked present when at least `return_min_stroops` (1) went back to paying addresses, a policy choice that describes money movement and says nothing about intent. In the dashboard, observed outgoing payments are shown in their own panel, apart from the assumed return steps of a scenario plan.

Ledger range: payment records carry no ledger number, so the range comes from the transaction lookups already made for fees. It is `from_looked_up_transactions` only when every counted transaction was looked up, `partial_from_looked_up_transactions` otherwise, and `unavailable` when no lookup reported a ledger. The evidence lists `ledger_range` under unknown fields unless it is complete.

## 22. Calculation trace as built (TRACE-01)

Code: `backend/app/core/trace.py` (`build_trace`), included in the evidence JSON as `calculation_trace`. It re-reads the stored scenario result; nothing is recomputed. Contents: every plan step with its index, kind, operation count, basis and fee (operations × per-operation fee, or unknown if the fee was not provided); every cost component with value (or unknown), formula, inputs, intermediates, unit, basis, missing inputs, and the step indexes and assumption names it rests on; the list of unknown inputs (missing ones, and optional ones assumed zero, labeled as such); a reconciliation (components sum equals the reported total; step fees sum equals the fee component); and `fee_comparison`.

`fee_comparison` keeps observed fees (`fee_charged` of the target's incoming payment transactions, each transaction once, with how many lookups succeeded) separate from the scenario-estimated fee (all operations of the hypothetical plan) and states `like_for_like: false`. Opportunity cost is a whole-plan component; it is not split per step. All steps are marked hypothetical.

## 23. Scenario player data as built (PLAY-01)

Code: `backend/app/core/player.py` (`build_player`), served by `GET /analyses/{id}/plan` and included in the evidence as `scenario_player`. Ordered steps with index, kind, description, operation count, amount and its asset, basis, `hypothetical: true`, cumulative operations and a cumulative fee (cumulative operations × per-operation fee, or `null` with a note when the fee is not provided). Opportunity cost is reported as `not_available_per_step`. `observed_transactions_included` is always false: observed transactions are never mixed into the steps. The endpoint reads the stored plan, so it works for any stored analysis that has a scenario (404 unknown id, 409 no scenario).

## 24. Plan comparison as built (PLANCMP-01)

Code: `backend/app/core/plan_comparison.py` (`compare_plans`, `evaluate_plans`), library level. It lines up results of the existing engines without changing them; `sponsored_fee` is adapted from its own result type. Each row: plan, version, status, cost, cost meaning, unit, data coverage, assumption names, missing inputs, validation status, observation, warnings. Rules: a plan with a missing required parameter has no cost and is excluded; rows are comparable only with the same cost meaning (`total_cost`), unit, observation and data coverage; the sponsored-fee row reports the actor's cost without sponsor-paid fees and is therefore listed as not comparable with totals (its no-sponsor total equals the controlled-target total); a lowest estimate is named only among two or more comparable rows, with the wording "among the compared plans only". Engines whose parameters are not supplied are listed as `not_evaluated`. It does not search for plans. Example (not real data): native, P=3, N=2, V=10 XLM: controlled_target, new_account and third_party_target are compared; third_party_target is far higher because the volume is spent.

## 25. Testnet experiment result (EXP-01..03)

A single native-asset instance of the controlled-target plan (P=3, N=2, V=10 XLM, one operation per transaction) was executed on Testnet; observed operations (10) and fees (1,000 stroops) equal the engine's fee component, and the balance changes equal the fees only (all principal returned). Details and limits are in `docs/EXPERIMENT.md`. The feasibility checklist item "plan executed on Testnet" remains `unverified` for any analysis, because the example was executed separately and by hand-built transactions, not from an analysis result; its note now says so.

## 26. Plan comparison API (PLANCMP-02)

`POST /analyses/{id}/plan-comparison` (`backend/app/services/plan_comparison_service.py`) takes optional parameter sets for `controlled`, `sponsored` (with `sponsor_access`), `new_account` and `third_party`, plus optional `costs`; the observation is the analysis' stored, observed activity, and the controlled and cost parameters default to the analysis' own. The output follows section 24, lists engines without parameters as `not_evaluated`, and is stored in the record (`result.plan_comparison`) so that the evidence includes it (`plan_comparison`) and its hash covers it; evidence hashes therefore change after a comparison is stored. Returns 404 for an unknown id, 409 when there are no observations or collection failed, 422 for unknown fields.

## 27. Flow endpoint (API-03)

`GET /analyses/{id}/flow` (`backend/app/core/flow.py`) returns observed payer→target edges (count, volume, up to a bounded list of operation ids and source URLs, truncation flag), assumed edges and steps in separate lists, funder and fee-payer records, coverage of the edge list and the data coverage status. Assumed edges exist only when the plan contains returns: one hypothetical return edge target→payer per observed edge with the same count and volume, with no source links and a note that it is not an observed transfer. Decision recorded: the endpoint listed in the architecture sketch was implemented instead of being dropped; the React dashboard keeps reading flow data from the analysis record.

## 28. Attestation endpoint (CONTRACT-04)

`POST /campaigns/{id}/attest` (`backend/app/api/campaigns.py`), optional and authorized only. Configuration is read from the environment at request time and never logged or returned: `ATTEST_API_TOKEN` (bearer token), `ATTESTOR_SECRET_KEY`, `REWARD_GATE_CONTRACT_ID`, `SOROBAN_RPC_URL` (Testnet default). If the token, key or contract id is missing the endpoint answers 503; a wrong or missing token answers 401. The body carries `analysis_id`, `policy_hash` (64 hex characters; must equal the campaign's) and `expires_at`. The attestation is built from the analysis' fresh evidence and is refused (422) unless the evidence hash verifies and the analysis and scenario are `complete` with an estimate; a period that had not ended counts as partial and is therefore refused. A contract or RPC failure is returned as 502 with the stage and transaction hash, never as success. The cost is the scenario estimate in XLM stroops with unit `XLM_STROOPS`, so the example policy compares it with a reward expressed in stroops of the reward token. The contract still trusts this one attestor and verifies nothing about history or the calculation.

## 29. Period not yet ended

A requested period whose end is later than the collection time cannot be fully observed. The analysis is reported `partial` with the reason "requested period ends in the future", and the coverage report states `period_ended_at_collection: false`. Complete coverage therefore requires a finished period, a walk that reached the period start or the end of the feed, and no source error or page cap.

## 30. Glossary (REPORT-03)

`backend/app/core/glossary.py`, served at `GET /glossary` and embedded in the evidence. Version 2.0: each entry has a group (observed, assumed or decision), a `short` (one plain sentence) and a `why` (why it matters to a grant or cashback decision-maker), and, under "Details", what it measures, how it is calculated, how to read it, and what it does not mean. The page `#/glossary` lists all entries, searchable and grouped. Observed values are read from the network, assumed values are inputs or modeled steps, and unknown values are never filled in. A stored evidence file keeps the glossary version it was made with; only newly built evidence carries 2.0. Every "?" marker in the dashboard must resolve to an entry (tested). The glossary explains terms; it adds no result.

## 31. Decision card (REPORT-04)

`POST /analyses/{id}/decision` (`backend/app/core/decision.py`). Inputs: a reward amount, its unit and, for a non-XLM unit, a hand-entered rate. Outputs: ratio = estimate / reward, net margin = reward - estimate, and a supported reward ceiling = estimate / acceptable ratio. The band (`within_policy`, `caution`, `outside_policy`, `cannot_decide`) comes from an editable example policy (acceptable ratio 1, caution ratio 0.5 by default; validated 0 < caution <= acceptable <= 1000). The policy is an example, not a scientific limit. The card says `cannot_decide` when the estimate is missing or partial, coverage is not complete, the reward is zero or has more than 7 decimals, a non-XLM unit is used (a hand-entered rate is always unverified), or the scenario used a manual conversion. It is decision support, not a fraud verdict; the stored card is part of the evidence (`decision_card`).

## 32. Key findings (REPORT-05)

`GET /analyses/{id}/findings` (`backend/app/core/findings.py`). At most five rule-based statements, flagged ones first: activity overview, largest payer share, self-payment share, single fee payer, shared funder, busiest-day share. Thresholds (0.5, 0.2, 0.5 for the three share rules) are returned with the findings. Findings use only observed values and neutral wording ("worth a look"); an address is not a person and a shared funder does not show common control. Rules that need at least two payer addresses (fee payer, funder) stay silent for a single payer.

## 33. Estimate support (REPORT-06, shown as Strong / Moderate / Limited)

`GET /analyses/{id}/confidence` (`backend/app/core/confidence.py`, version 1.2; the endpoint and the stored codes keep the name `confidence` and the values High / Medium / Low, and the response adds `support` = Strong / Moderate / Limited, which is what the dashboard shows). It is a rule-based summary of how well the collected data and the stated parameters support the estimate. It is not a probability of fraud, not a statistical confidence level or interval, not a guarantee that the estimate is accurate or that the plan would work, and not a statement about the target. Display names: High→Strong, Medium→Moderate, Low→Limited. Limited (Low): no scenario or estimate, failed data, or four or more assumed optional parameters. Moderate (Medium): partial data, scenario not complete, feasibility not validated, one to three assumed parameters, or a hand-entered conversion. Optional parameters counted: other non-recoverable cost, external service, account acquisition. The reasons that lowered the label are listed.

## 34. Account acquisition and example profiles (MODEL-08)

`account_acquisition_stroops_per_account` is a per-payer-account price added to the external-service component (lump sum plus unique payers times the price). Not provided means zero is assumed and disclosed; an explicit zero is accepted with a warning. Scenario version 0.2.0 for controlled target, sponsored fee and new account; older stored analyses (0.1.0) are shown but cannot be varied. `GET /analyses/{id}/profiles` recalculates three labelled example profiles through the sensitivity path (low: rate 0.02 and no acquisition cost; base: rate 0.05 and 10,000,000 stroops per account; high: rate 0.15, 100,000,000 stroops and fee 200). They are illustrations, not measured attacker types.

## 35. Network parameters and Mainnet (DATA-06)

With `use_network_parameters`, the base fee (if not given) and the base reserve are read from the latest closed ledger on Horizon. Each parameter is recorded as fetched, entered by the user, not provided or not fetched, with the URL, ledger and time (`network_parameters` in the result and the evidence). A failed fetch is recorded and nothing is substituted. The base fee is not the price during a fee surge. Public-network analyses are read-only; `POST /campaigns/{id}/attest` refuses them (422).

## 36. Testnet validation (MODEL-09)

A second plan (7 payments, 3 payers, 20 operations) was executed on Testnet after its expected fee and operation count were written down: 20 of 20 transactions succeeded, 2,000 stroops in fees as expected. Probes: one transaction with three operations was charged three times the base fee; the 101-operation limit was only checked in the SDK, not on the network; a `create_account` below the minimum balance failed with `op_low_reserve`. `build_validation` (`backend/app/core/validation.py`, evidence key `testnet_validation`) reports `feasibility_validated` true only for controlled target, native asset, 100 stroops per operation and a complete result, lists the transaction references and states what is not covered. This does not change the engine's own checklist or the confidence label, and it is not a minimum or a Mainnet statement.

## 37. Shareable view (REPORT-07)

`#/share/{id}` renders the evidence JSON alone (so the display is what the hash covers) in a read-only, printable layout with limitations and the hash disclaimer. No extra access control is applied.

## 38. Monte Carlo cost range (MODEL-10)

Code: `backend/app/core/montecarlo.py`; `POST /analyses/{id}/monte-carlo`, `GET /analyses/{id}/monte-carlo/defaults`. The stored scenario is re-costed through the same mechanism as sensitivity, with parameter values drawn uniformly between stated bounds. Sampled parameters: annual opportunity rate (grid of 0.0001), base fee per operation, account acquisition per account, other non-recoverable expenditure, external service (whole stroops). The generator is `random.Random(seed)`; every draw is an integer on a fixed grid, parameters are drawn in sorted-name order, so the same seed, sample count and bounds give the same result. Percentiles are nearest-rank on integer stroops (p5, p25, p50, p75, p95), the mean is rounded half-up. Default bounds span the low and high attacker profiles (section 34), so the range matches the profile table; they are example assumptions, not market data. A percentile is not a probability, and the range is not a proven minimum or maximum. Samples without an estimate (a required input missing and not sampled) are counted, never treated as zero; if none has an estimate no range is stated. Nothing is stored; the seed and distributions are part of the response.

## 39. Contract (SAC) transfers (DATA-05)

Code: `backend/app/stellar/sac_transfers.py` (parser), `backend/app/core/contract_transfers.py`, collected in `collector.py` from `invoke_host_function` records the feed walk already returns (no extra request). Decision: SAC transfers are shown as their own observation (`result.contract_transfers`, evidence 1.5) and are NOT counted as payments: they do not change the payment count, payers, volume, the estimate or what coverage "complete" means. Listed are transfers of the requested asset, in successful transactions, inside the period, that involve the target and appear in the target's payments feed. Custom token contracts, other events, operations without balance changes and x402 are only counted as "not interpreted". Whether such transfers should count as payments in a later metric version is a separate product decision.

## 40. Testnet probes for the sponsored-fee and new-account plans (MODEL-05/06)

`demo/scripts/model05_07_probe.py`, results in `demo/experiments/model05_07-results.json`, one run on Testnet with throwaway accounts and expectations written before the run. (1) A fee-bump paid by a sponsor for a single-operation payment: Horizon showed the sponsor as fee account and the sponsor was charged 200 stroops at a base fee of 100 (one extra operation fee for the wrapper); the payer lost only the payment amount. The sponsored-fee result does not include that overhead and says so in a warning. (2) An account created with exactly 1 XLM (two base reserves) exists with that balance; merging it back with its own fee failed (`tx_insufficient_balance`), while it worked with a 100-stroop buffer or with the fee paid by the funder. The new-account plan states this in its assumptions and feasibility notes; its cost math is unchanged. One run on Testnet, native asset only: not Mainnet, not issued assets, not a proof for other conditions.

## 41. Coverage summary and source records of findings (HACK-02)

The overview shows "What this analysis covers", written only from the stored collection record: network, address, period and asset; what is counted (classic payments to the target); what is shown apart and not counted as payments (payments sent by the target, contract transfers); what is not counted (other operation kinds, other assets, records left out); the collection status, pages and records read, gaps, and the source with its collection time.

Each finding and structural signal on the Payments tab opens a "What this rests on" path: observed statement, data used, what is calculated (with its rule and threshold) as opposed to observed, limits, and sources. `backend/app/core/refs.py` attaches a `refs` object (findings version 2.1, signals 1.4, evidence 1.6) with one of three bases:

- `direct`: the listed records are the ones the rule used (the payments of the largest payer, of the busiest day or hour, with the most common amount, sharing a transaction, sent by the target itself; payments the target sent to addresses that paid it; the creation records of payer accounts with one creator). The link is the Horizon URL stored at collection time. At most 25 are listed and `total` gives the full count; a rule that matched nothing says so.
- `all_inputs`: the statement is computed from all counted payments (gap regularity, payer turnover, concentration index), so no subset is singled out and none is listed.
- `none`: no per-record list is stored (for example which transactions a fee payer paid for: only counts are kept), or the signal could not be described. The path says so and points to the evidence file.

When a finding and a signal describe the same check, the page keeps the source list that names records. Verified once on Testnet by reading the linked operations from Horizon (2026-12-31): a creation link was the `create_account` of the payer by the stated creator, and a payment link was the payment of the largest payer to the target. This is a spot check, not a proof for every analysis.

## 42. Layers of the flow drawing (HACK-03)

The drawing on the Payments tab has three layers that can be switched off one by one. Every line comes from stored data:

1. **Observed: payments in.** One dotted trail per payer address (the 10 largest; the rest are named in a note, not drawn).
2. **Observed: payments sent by the target.** Drawn from the stored `outgoing.operations` (classic payments only). A return arrow is drawn only for a payer address that the target actually paid in the period; the payments to every other address are added up in one row, "other addresses". Payments to payer addresses that are not drawn are counted in a note. If outgoing payments were not collected for the analysis, or only in part, the page says so instead of drawing nothing silently.
3. **Assumed plan steps.** Listed apart, never drawn between addresses, because the plan data does not say which addresses a plan would use. A step opens its description, says it is not observed and links the step player. The earlier arrows that were drawn for every payer whenever the plan had a return step were decorative and are removed.

Selecting a row shows the source links of the incoming payments and of the payments the target sent (the first 25). The page states that path payments, account merges, claimable balances and contract transfers are not drawn, and that an arrow does not say why money moved. The split of sent payments is `frontend/src/flowLayers.ts` (unit-tested).

## 43. Two targets side by side (HACK-04)

`POST /analyses/side-by-side` (`backend/app/core/side_by_side.py`, version 1.0) places two stored analyses next to each other. It is separate from `POST /analyses/compare`, which stays the period comparison for one address and still blocks different targets. The rules are returned with every answer and shown on the page.

- **Blocking** (values are listed, no difference or ordering is stated): a failed side or one with no result; different network; different asset; different period length. Version 1 requires equal lengths because counts, volumes and estimates grow with the length; the start dates may differ (a warning).
- **Blocking only the estimates:** different scenario or version, a missing estimate, different scenario or cost parameters (the differing parameters are listed), because a cost difference could then come from the assumptions instead of the targets.
- **Warnings:** a different start of the period, partial or different data coverage, payments sent by the target collected on one side only, a data label on either side (for example synthetic or recorded data; it is shown with that side), the same address on both sides.
- A direction ("higher", "lower", "equal") is stated only for a metric whose comparison is not blocked and only when both collections are complete; with a partial side the values are shown without an ordering.
- Compared metrics: payments counted, distinct payer addresses, payment volume (observed) and the plan estimate (calculated under assumptions). Differences are descriptive and are not evidence about either account.

The page is `#/side-by-side/{left}/{right}`, reached from the history page (tick two rows, "Side by side"). It reads the stored analyses and changes nothing.

## 44. Assumption lab, validation card and sampled range (HACK-05)

- **Assumption lab.** "What if an assumption were different?" now draws two stacked bars on one scale, the saved estimate and the what-if, one segment per cost component, with the same numbers in a table, the changed input named and the unit (XLM) and the source of the fee (read from the network or entered by the user) stated. A component without an amount is listed as unknown and a component nobody provided is "not included"; neither is drawn as zero. The what-if reuses `POST /analyses/{id}/sensitivity`, which stores nothing; the saved analysis and the evidence hash are unchanged (tested). The response gains `no_effect`: changed parameters that alone leave the estimate as it was for the scenario; the page says so instead of showing an unchanged bar silently. A test runs all six controls and requires each to move the estimate or to be listed in `no_effect`.
- **Testnet validation card.** Shows one recorded run (model expected against Horizon recorded: operations and fees), labelled "Recorded run, {date}. Not checked live when this page was opened", states what cannot be observed on chain (opportunity cost, external services, the price of obtaining accounts), lists the tested conditions, what is not covered and the transaction references, and names the other recorded runs without showing them as live checks.
- **Sampled cost range** (MODEL-10) now sits in a closed "Advanced" group with a neutral name. Its bounds are example assumptions the user sets; percentiles are outputs of the model under those distributions, not the probability of a real-world attack, not an empirical confidence interval and not an expected cost. No further modelling was added.

## 45. Next steps and the Soroban explanation (HACK-06)

- **What you can do next** follows the decision card. The opening sentence depends on the band (within policy, caution, outside policy, cannot decide) and is deliberately hedged in each case; four options follow (ask for more information, check the sources, try other assumptions, hand over for manual review) with no recommendation, and a warning that a false positive is possible in either direction.
- **Optional: record the result on Soroban (Testnet)** is in the Evidence tab. It explains the three steps (off-chain analysis, one attestor signs, on-chain comparison and payout), the trust model (the attestor is trusted; the contract verifies neither the history nor the calculation), that only Testnet is used and that the page has no control that sends a transaction. The recorded run is `demo/records/soroban_testnet.json` (copied to `frontend/src/data/`, a test keeps the two equal): contract `CBJ7DIPD…AIB3G`, create campaign, attest and claim, each read back from Horizon on 2026-12-31 (successful, ledger, time, fee). The page labels it a dated record and does not re-check the network when it opens. The rejected calls (duplicate attestation, wrong policy hash, second claim) fail at simulation and leave no transaction.
- The recorded run was made with `demo/scripts/contract04_live.py`, which still passed the model version `controlled_target@0.1.0` after the scenario moved to 0.2.0; the contract therefore refused the first attempt at simulation (campaign created, attestation refused, no attestation recorded). The scripts `contract03_e2e.py` and `contract04_live.py` now use `controlled_target@0.2.0`; `contract03_e2e.py` was not re-run.

## 46. Recorded demo data (HACK-07)

`POST /analyses/import-recorded` (`backend/app/core/recorded.py`, version 1.0) loads a stored analysis and its original evidence file with no network access. It refuses a file whose evidence does not match its own hash, belongs to another analysis, differs from the analysis in target or period, or whose analysis is unfinished; nothing is stored in that case. A loaded recording becomes a new analysis (new id and time) whose request label starts with "RECORDED DEMO DATA" (the original label, for example the synthetic-data label, is kept after it). The original evidence document is stored whole and unchanged and is served by `GET /analyses/{id}/recorded/original-evidence`. Everything else the dashboard shows is recomputed from the stored result, so `GET /analyses/{id}/evidence` is a derived document with its own hash. `GET /analyses/{id}/recorded` returns both hashes, whether the original still matches its own content, and why they differ (a new analysis id and time are part of the evidence; an older evidence version is built by older code). The original hash is never presented as valid for the derived content, and the Evidence tab says so. `demo/scripts/load_recorded.py` loads the five recordings in the repository and prints both hashes.

DEMO-02 was regenerated on 2026-12-31 with new throwaway accounts (Friendbot, Horizon; all eight payment transactions read back successful). The first generation is archived unchanged in `demo/records/demo02_archive_2026-12-28/`.

