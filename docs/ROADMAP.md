# Cost-to-Fake — Roadmap

Status: Plan. Phase 0 (discovery and skeleton), Phase 1 (activity analysis on Testnet data, library level) Phase 2 (scenario engine, fixture-tested, not executed on Testnet) Phase 3 (API, history, evidence, comparison) and Phase 4 (dashboard) are complete per `BACKLOG.md`. Later phases are not started; their implementation and integrations are not assumed complete.

## Product direction

Cost-to-Fake examines existing Stellar activity and reports scenario-based estimates for reproducing selected metrics. The user decides; Soroban automation is optional. An output is not proof of fraud or a guaranteed global minimum.

## Document responsibilities

- `ROADMAP.md`: phases, ordering, dependencies, and exit criteria.
- `BACKLOG.md`: the single current source for task status, verification evidence, results, and notes.
- `SPRINTS.md`: implementable sprints/subsprints with boundaries and acceptance criteria.
- Technical decisions remain consistent with `ARCHITECTURE.md`; calculation rules with `METHODOLOGY.md`.

## Phases

| Phase | Goal | Dependency | Exit criteria |
|---|---|---|---|
| 0. Discovery and skeleton | Verify available data and integration boundaries | None | Verified/partial/unknown result, evidence, and open blockers for each topic |
| 1. Activity analysis | Payments, metrics, and relationships from a real address | Phase 0 data discovery | Correct controlled-example results, pagination, and partial-data status |
| 2. Scenario engine | One explainable imitation plan and cost | Phase 1 data contract | Reproducible calculation with visible assumptions, steps, and components |
| 3. API and reporting | Analysis, history, evidence, and follow-up questions | Phase 1–2 interfaces | Create/view analysis with honest status and comparison compatibility |
| 4. Dashboard | Show all eight selected investigation sections | Phase 3 data contracts | Address-to-report workflow; distinguish observations and assumptions |
| 5. Soroban | Optional incentive policy | Policy and analysis contracts | Testnet flow with authorization, duration, matching, and payment checks |
| 6. Extensions | Additional scenarios and activity types | Working core | Separate plan and validation per scenario, if time allows |

## Dependencies and parallel work

Once the payment data contract is stable, the pure scenario calculations may be developed. Contract unit tests may proceed before the dashboard once the data/attestation contract is agreed; end-to-end integration still requires both analysis and contract. The UI may use clearly labeled fixtures, which does not mean live data integration is complete.

## MVP scope

The first working data path is classic Stellar payments to a target for a selected period and asset. Dashboard scope includes flow graph; funder and fee-payer relationships; daily timeline; assumptions/data quality; sensitivity; grant comparison; follow-up questions; and analysis history. One controlled-target scenario. Soroban is optional for the core report.

General contract-address activity and x402-specific identification are unverified. Sponsored-fee, new-account, and third-party-target scenarios belong in phase 6. Unsupported fields are reported as unknown/out of scope, not invented.

## Delivery criteria

1. Real Testnet activity produces observations, source references, and data status.
2. One scenario provides an inspectable plan, breakdown, and assumptions; unknowns are visible.
3. Dashboard separates observations from assumptions; all selected sections are accessible.
4. If Soroban is implemented, demonstrate authorized attestation, payment/rejection, and refund on Testnet; otherwise state its status.
5. README, evidence, and backlog verification notes reflect reality.

## Schedule

Phases are not calendar promises. Add estimates after team capacity and available time are known. If scope is tight, discuss prioritization with the user; do not mark unfinished features DONE.
