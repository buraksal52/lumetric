# Design: payments sent by the target (DATA-09)

Status: **approved by the user on 2026-12-29 and implemented under DATA-10.** The text below is the design as proposed; [BACKLOG.md](BACKLOG.md) records what was built and verified.

## Purpose

Today Lumetric counts only payments *to* the target. To describe how much of the money came back out, it also needs the payments the target *sent*, and a statement of how complete that data is. This design adds that with the smallest change to the collector.

## What the existing walk already sees

`GET /accounts/{target}/payments?order=desc&limit=200` returns every payment-like operation in which the target is a party, newest first. `collect_payments` already reads each record and today discards the target's own outgoing payments under the `excluded["not_to_target"]` counter. So outgoing `payment` operations are **already fetched** by the same walk, over the same pages and the same period. No extra Horizon request, endpoint or page limit is needed.

## Proposal

1. **Collection.** In the existing loop, a `payment` record with `from == target`, `to != target`, a successful transaction, inside the period and in the requested asset is kept as an *outgoing payment* (new list `outgoing`, same `PaymentOperation`-style model with `payer` replaced by `recipient`). Self-payments (`from == to == target`) stay as they are today. Nothing else about incoming collection changes.
2. **Paging and limits.** Unchanged: 200 records per page, the existing `DEFAULT_MAX_PAGES = 50` cap (10,000 records of any type), stop at the first record older than the period start. Incoming and outgoing share this one budget, so they share one walk.
3. **Behaviour at a limit.** When the walk stops on `page_cap` or `source_error`, the result is `partial` with the existing reason, for incoming *and* outgoing alike. It is never `complete`. Records beyond the stop are unknown, not zero.
4. **Coverage reported separately.** The coverage report gets a block `outgoing` next to the incoming one: `status` (complete / partial / failed, always equal to the walk's status because both come from the same feed), `records_counted`, `excluded` reasons for the outgoing side (other asset, failed transaction, not a plain `payment`), and the stated scope. It is reported separately so the report can say "incoming complete, outgoing not collected" for old records and for any future case where the two sources differ.
5. **New meaning of "coverage complete".** Complete means: the walk reached the period start or the end of the feed without a source error or page cap, **for classic `payment` operations in both directions**. Path payments, claimable balances, account merges, contract (Soroban) transfers and operations inside other transactions remain unsupported and are listed as such. Money that left the target by those means is **not** in the outgoing total; the report says so.
6. **Derived numbers (DATA-10).**
   - `returned_to_payers` = sum of outgoing payments whose recipient is an observed payer of the period, in the requested asset, in stroops.
   - `returned_share` = `returned_to_payers / observed incoming volume`, exact Decimal with stated rounding, shown only when both sides are determinable and the incoming volume is above zero.
   - `net_remaining_volume` = incoming volume − `returned_to_payers`, an integer; it can be negative if more was returned than received in the period, and the report states that.
   - Outgoing payments to addresses that are not observed payers are listed separately as *other outgoing*, with no interpretation.
   - Payments returned in a later period are outside the figures; the period is stated next to them.
7. **`return_loops` signal.** Becomes determinable only when the outgoing data is complete for the period. It is `not_determinable` when outgoing data is missing or truncated (including every record stored before this change). Wording describes money movement ("X of Y stroops went back to the same addresses within this period"), never intent.
8. **UI.** Observed outgoing edges are drawn and labelled separately from the assumed return steps of a scenario plan; the two are never merged into one figure.

## Effect on stored analyses

Existing records have no outgoing data. They load with `outgoing = unknown`, `return_loops` stays `not_determinable`, and their stored evidence hash does not change. A new analysis is needed to obtain outgoing figures. Evidence version and glossary version are bumped when DATA-10 is implemented; the evidence hash covers the new fields from then on.

## Documents to update in DATA-10

- `METHODOLOGY.md`: the meaning of complete in both directions, the outgoing definitions above, and what is not counted.
- `ARCHITECTURE.md`: the collector emits incoming and outgoing from one walk; the new coverage block.
- `README.md`: one line stating that returns are now observed for classic payments, with the limits.
- Glossary: entries for outgoing payments, returned share and net remaining volume (each with measures, calculated, read, not_mean, short, why, and group *Observed*).

## Limits and risks

- **A returned share is a description, not a verdict.** Money moving back to its senders has many ordinary explanations (refunds, cashback, exchange flows).
- The page cap can hide the older part of a busy account; the partial status and reason say so.
- The feed lists classic operations only. Outgoing contract or path-payment flows are invisible and are called out as unsupported.
- Multiple assets: only the requested asset is summed; other-asset outgoing payments are counted as excluded, not converted.
- Unproven on Mainnet-scale accounts; the first verification target is Testnet with the existing controlled two-target demo (known returns), plus offline fixtures: no outgoing, full return, partial return, truncated feed, mixed assets.

## Decisions approved by the user (2026-12-29)

1. Approve using the **same walk and the same page budget** (no new request), accepting that a busy account may be `partial` for both directions.
2. Approve the definitions of **returned share** (observed payers only, requested asset, same period) and **net remaining volume** (may be negative).
3. Approve that **`return_loops` stays `not_determinable`** for every stored record until a new analysis is run.
