# Lumetric — Roadmap

Status (2026-12-31): phases 0–16 are complete per `BACKLOG.md`; phase 17 (Sprint 20) is in progress, stage by stage (HACK-01 done). All phases and Sprints 16–19 (plain-language glossary, more signals, payer account fields, outgoing payments) are complete per `BACKLOG.md`; the Sprint 15 ideas (Monte Carlo ranges MODEL-10, batch comparison REPORT-08, structural signals DATA-07) are built. This status line can lag; `BACKLOG.md` is authoritative.

## Product direction

Lumetric examines existing Stellar activity and reports scenario-based estimates for reproducing selected metrics. The user decides; Soroban automation is optional. An output is not proof of fraud or a guaranteed global minimum.

Phases 11–13 add decision support around the existing estimate: explained metrics, a decision summary with an editable example policy, neutral findings, and a confidence label. The reward size, not the transaction fee level, is expected to drive the ratio on Stellar; the report must say so. Monte Carlo ranges (MODEL-10), batch comparison (REPORT-08) and structural signals (DATA-07) were added afterwards.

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
| 7. Integration and backend explainability | Reconcile branches; coverage report, calculation trace, scenario player data, plan comparison | Phase 3 interfaces; Phase 6 scenarios for comparison | Each item inspects what exists first and adds only the gaps; no UI dependency |
| 8. Testnet scenario experiment | Execute one controlled, native-asset example of the controlled-target plan and compare it with the estimate | Phase 2 plan; Testnet access | Recorded transactions; differences explained; one example is not a minimum |
| 9. Dashboard additions | Views for coverage, trace, scenario player and plan comparison | Phase 4 dashboard; matching Phase 7 data | Observed data and hypothetical steps shown separately |
| 10. Optional API connections | Flow endpoint decision; attestation endpoint | Phase 3, Phase 5 | Decision recorded; optional, not needed for the core report |
| 11. Report and decision layer | Make the report decision-ready: glossary, decision card, findings, confidence | Phase 3–4 | Every displayed metric explained; card never decides on missing or partial data |
| 12. Model credibility and data | Explicit acquisition cost, live network parameters, estimate vs actual on Testnet | Phase 2–3 | Parameters have visible source; feasibility validated only for tested conditions |
| 13. Demo and delivery | Two-target synthetic demo, aligned documentation, optional shareable report | Phase 5, 11–12 | Reproducible demo with transaction references; docs match the backlog |
| 14. Extras and glossary | Monte Carlo spread (MODEL-10, advanced), batch ranking, structural signals, plain-language glossary | Phase 11–13 | Signals and ranges are descriptive, never a verdict; every metric has a plain entry |
| 15. More observations | Signals from stored data, cost normalization, payer account fields, payments sent by the target, contract transfers shown apart from payments | Phase 14 | Observed and assumed items stay separate; unknown is never shown as zero |
| 16. Result page redesign | Four tabs, plain language, drawings from the data (UI-07, UI-08; direct user requests) | Phase 11 | Every earlier feature stays within two clicks; no horizontal scroll at 390 px |
| 17. Hackathon preparation | Sprint 20: wording, coverage and evidence path, layered flow, two targets side by side, assumption lab, decision next steps, demo resilience | Phase 13–16 | Each stage approved by the user; recorded and live data never presented alike |

## Intentionally not done

Nothing is deferred in `BACKLOG.md` any more: Monte Carlo ranges (MODEL-10), batch comparison of addresses (REPORT-08, API and history view) and structural signals (DATA-07) are done. DEMO-01 was split into DEMO-BE and DEMO-UI, both done. Also out of scope by design: a fraud verdict, a proven minimum cost, a count of real people, and contract or attestation flow on Mainnet.

## Dependencies and parallel work

Once the payment data contract is stable, the pure scenario calculations may be developed. Contract unit tests may proceed before the dashboard once the data/attestation contract is agreed; end-to-end integration still requires both analysis and contract. The UI may use clearly labeled fixtures, which does not mean live data integration is complete.

## Demo split

The former single demo task (DEMO-01) is split. DEMO-BE (backend demo) depends only on the backend analysis and evidence path and can be delivered without any dashboard. DEMO-UI (dashboard demo) depends on the dashboard tasks. Later items (Phase 7–9) enrich a demo only if they are finished when the demo is prepared; they are not dependencies.

## Order and parallel tracks

Phase 7 starts with INT-01 because several later items touch the shared API module that also changed on another branch. COV-01, TRACE-01 and PLAY-01 are independent of each other and of the UI. Plan comparison (PLANCMP-01) reuses the Phase 6 engines without rewriting them. The Testnet experiment (Phase 8) needs only the Phase 2 plan and Testnet access. Phase 9 is frontend work for the dashboard track and starts after the matching backend data exists.

## MVP scope

The first working data path is classic Stellar payments to a target for a selected period and asset. Dashboard scope includes flow graph; funder and fee-payer relationships; daily timeline; assumptions/data quality; sensitivity; grant comparison; follow-up questions; and analysis history. One controlled-target scenario. Soroban is optional for the core report.

General contract-address activity and x402-specific identification are unverified. Sponsored-fee, new-account, and third-party-target scenarios belong in phase 6. Unsupported fields are reported as unknown/out of scope, not invented.

Mainnet is read-only analysis only; the contract flow stays on Testnet. Thresholds in the decision card are an example policy, not a scientific limit.

## Delivery criteria

1. Real Testnet activity produces observations, source references, and data status.
2. One scenario provides an inspectable plan, breakdown, and assumptions; unknowns are visible.
3. Dashboard separates observations from assumptions; all selected sections are accessible.
4. If Soroban is implemented, demonstrate authorized attestation, payment/rejection, and refund on Testnet; otherwise state its status.
5. README, evidence, and backlog verification notes reflect reality.

## Schedule

Phases are not calendar promises. Add estimates after team capacity and available time are known. If scope is tight, discuss prioritization with the user; do not mark unfinished features DONE.
