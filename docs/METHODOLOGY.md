# Cost-to-Fake — Calculation Methodology

Status: Design. Section 2 (observations) is implemented and tested on Testnet data; sections 3–7 (scenario, cost, sensitivity, evidence) are not yet implemented, and no scenario plan has been validated on Testnet.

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

The grant ratio is `scenario estimate / positive grant amount`. Both must use the same unit. For different assets, record the conversion rate, timestamp and source, or that it was entered manually. This ratio is not a fraud probability, certain profit, or safety score.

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
