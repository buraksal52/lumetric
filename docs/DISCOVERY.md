# Cost-to-Fake — Discovery Notes (Sprint 0)

Evidence recorded during discovery. Observed on Stellar **Testnet**, 2026-12-27; Testnet is reset periodically, so the example references may stop resolving. Nothing here is Mainnet evidence.

## DISC-02 — Payment data discovery (source: Horizon Testnet `https://horizon-testnet.stellar.org`, v30.0.0)

Probe script: `demo/scripts/disc02_payments.py` (read-only, stdlib). Endpoints used: `/accounts/{id}/payments`, `/payments`, `/transactions/{hash}`, root.

### Example references

- Issued-asset payment (USDC, issuer `GBBD47IF…LFLA5`), ledger op `27807185937395713`: https://horizon-testnet.stellar.org/operations/27807185937395713 (tx `b2991748dd2cbc550081351d21c442f6a0e964a7d6ab59d4db448304428e5a7d`). Target `GAIPQXYC…C6MLE` had only 2 records, so it demonstrates fields, not volume.
- Native payment, op `27807151577653249`: https://horizon-testnet.stellar.org/operations/27807151577653249 (a self-payment, 0.0000001 XLM, from a high-frequency Testnet account; used for pagination).
- Failed-transaction record (only visible with `include_failed=true`), op `27807198822293513`, tx `4fddd65f…985cd8` (type `create_account`).

### Available fields (payment operation)

`id`, `paging_token`, `transaction_successful`, `source_account`, `type`, `created_at` (UTC, second resolution), `transaction_hash`, `asset_type`, `asset_code`/`asset_issuer` (issued assets only; absent for native), `from`, `to`, `amount` (string, 7 decimals), `_links.self` / `_links.transaction`.

Not in the payment record (needs `/transactions/{hash}`): `fee_charged`, `max_fee`, `fee_account`, `operation_count`, fee-bump (`fee_bump_transaction`/`inner_transaction`). Verified on one tx (plain tx: fee_account = source_account, `fee_bump_transaction: null`). Muxed-address and fee-bump behaviour not verified beyond that.

### Pagination, filtering, limits

- Cursor pagination via `_links.next.href`; `limit` max 200 (`limit=201` → HTTP 400); past-the-end page returns 0 records. 200/200 unique IDs over 4 pages (no duplicates seen, but deduplication by operation ID is still required).
- `order=desc|asc` works. **`start_time`/`end_time` is not honored** on `/accounts/{id}/payments` (a `start_time` in 2099 still returned records, no error). The `[start, end)` period must be applied client-side on `created_at`, by walking pages (desc until `created_at < start`).
- Failed transactions are excluded by default; `include_failed=true` adds them and `transaction_successful` marks them. Keep the default and still check the flag.
- No `X-RateLimit-*` headers were returned by this endpoint; rate limits are therefore unknown, not "none".

### Asset identification

Issued assets: `asset_type` (`credit_alphanum4`/`credit_alphanum12`) + `asset_code` + `asset_issuer`; native: `asset_type = native` with no code/issuer. Asset filtering is client-side.

### Scope observations

- `/accounts/{id}/payments` returns more than `payment`: `create_account`, `account_merge`, `path_payment_strict_send/receive`, and (global feed) `invoke_host_function`. A global sample of 200 records contained 103 `invoke_host_function`, 50 `payment`, 42 `create_account`, 3 `path_payment_strict_receive`, 2 `account_merge`. The classic `payment` type must be selected explicitly; path payments, create_account (carries `starting_balance`, not `amount`) and contract activity are out of the first data path unless added by a documented decision.
- Period coverage: Testnet history starts at ledger 128 (first ledger closed 2025-12-17T17:30:12Z); the probed accounts only had ~1 day of history. Coverage of long periods and volume limits for large addresses are **not verified**.

### Result summary

Verified: payment fields, issued/native asset identification, cursor pagination, page limit, failed-transaction handling, absence of server-side time filter. Not verified: rate limits, large-address performance, muxed accounts, fee-bump resolution, path-payment handling, long-period coverage.

## DISC-03 — Relationship and integration discovery (Testnet, 2026-12-27)

Each topic is a separate experiment. Status vocabulary: verified / partial / unknown. Scripts: `demo/scripts/disc03_soroban.py` (exp. 4); exp. 1–3 were ad-hoc read-only Horizon queries on the endpoints named below.

| # | Topic | Status |
|---|---|---|
| 1 | Funder (first known funder of an account) | **partial** |
| 2 | Fee payer / fee-bump | **verified** for Horizon-visible fields; resolution rules beyond that unknown |
| 3 | Contract activity | **partial** (SAC asset transfers only) |
| 4 | Python–Soroban interaction | **verified** for RPC read, SAC transfer submit and a custom spike contract call; contract business logic untested |

### 1. Funder — partial

- `GET /accounts/{id}/operations?order=asc&limit=1` returns the first operation; if it is `create_account`, the `funder` field names the creator. Example: `GAIPQXYC…C6MLE` was created by `GAIH3ULL…ZNSR` (starting balance 10000 XLM; this is the Testnet friendbot's creator account), op `27807155872608257`, tx `90f091d3…c232`.
- Among 12 recent payers sampled: 7 first ops were `create_account` (6 funded by the same `GAIH3ULL…` account), 5 started with `begin_sponsoring_future_reserves`. In the sponsored case (e.g. `GBBYRKHT…2TBN`, tx `12673f9f…6d09`) the `create_account` op follows in the same transaction; `funder` is that op's source, and the reserve payer is the sponsor. Whether those are the same party, and who economically funded the balance, was **not** resolved.
- Not verified: accounts that received their first funds some other way than `create_account` (e.g. a payment cannot create an account, but account history may be pre-reset or merged), accounts re-created after `account_merge`, and a "first funder" notion beyond account creation. A shared funder is not proof of common control, and a friendbot funder says nothing about a person. Report unknown when the first operation is not `create_account`.

### 2. Fee payer and fee-bump — verified (observed fields)

- `GET /transactions/{hash}` exposes `fee_account`, `source_account`, `fee_charged`, `max_fee`, `operation_count`, and for fee-bumps `fee_bump_transaction` + `inner_transaction`. In 200 recent global transactions, 20 were fee-bumps and in exactly those 20 `fee_account != source_account`. Example fee-bump tx `6bef4e68…263ebb` (fee_account `GAFT2AW6…BFGV`, inner source `GDMDPWSH…GDDM`, fee_charged 200, max_fee 20000, 1 operation).
- The fee is charged **per transaction**, not per operation; `operation_count` is separate. Fee accounting must therefore be taken from the transaction once (consistent with the "count fees once" rule). `fee_charged` can differ from `max_fee`, and for Soroban transactions it includes resource fees (e.g. 6942 stroops for the SAC transfer below).
- Not verified: muxed fee accounts, fee refunds, and how fee-bump relates to other fee-payer relationships at scale. A different fee payer is not itself suspicious.

### 3. Contract activity — partial

- Horizon's account payments feed includes `invoke_host_function` operations with an `asset_balance_changes` array (`type: transfer`, `from`, `to`, asset, `amount`). All 64 invoke ops in a 200-record global sample carried it. Example op `27807263246921729` (USDC transfer from contract `CBX657PJ…POMEH` to `GAWLAXVX…Y5DQ`); `/operations/{id}/effects` shows `contract_debited` + `account_credited`. The account feed of the receiving account does contain this op.
- 0 of the sampled classic `payment` ops had a `C…` destination.
- So Stellar Asset Contract (SAC) transfers visible through `asset_balance_changes` are partially observable. Arbitrary contract events (custom tokens, application logic) were **not** examined; no generic contract-address support is claimed. x402-specific detection is unknown. `DATA-05` stays deferred.

### 4. Python–Soroban interaction — verified (limited)

- With `stellar-sdk` 17.1.0 against `https://soroban-testnet.stellar.org`: `getHealth` = healthy; `getLatestLedger` works; a read-only `simulateTransaction` of native-asset SAC `balance(account)` (SAC id `CDLZFC3S…GCYSC`) returned a result and `min_resource_fee` 7166 stroops.
- Write path (`--submit`, throwaway keys in memory only, funded by Testnet friendbot): SAC `transfer` of 1 XLM, prepared with simulation, signed, sent, polled to `SUCCESS`. Tx `12d87c02…2cfc` in ledger 6474407: https://horizon-testnet.stellar.org/transactions/12d87c022fbb4cd6c9be081200d26b1f1e37ea4f394a7f2c7bd006326a332cfc (fee_charged 6942, one `invoke_host_function`, balance change 1 XLM as expected).
- Custom contract (4c): after installing Rust 1.101.0 + wasm32v1-none and Stellar CLI 30.1.0, `contracts/reward_gate` (soroban-sdk 30.1.0, one spike fn `ping(u32)->u32`) passed `cargo test` (1 test), built with `stellar contract build`, and was deployed to Testnet: contract `CCWT6TJKA6OWTYKIFL6TCKFGAFQZPGFG2M5434RZ67ZYFFK4EEK64HXB` (deploy tx `6f09cb0b…7f91`). `demo/scripts/disc03_custom_contract.py` invoked `ping(41)` from Python via stellar-sdk: tx `59f0f4d2cf41dab4d0c68078527d3977d25699e2f3b356b6868ab2e864b3dfae` SUCCESS, return value 42. This is only the call path; no reward-gate logic exists or is verified.
- Environment issues found: `friendbot.stellar.org` returns HTTP 403 (error 1010) for Python's default `urllib` User-Agent; a generic UA works. Contract authorization, attestation and refund flows remain unverified (CONTRACT-01..03). The Testnet deployer key lives only in the local Stellar CLI identity store (`~/.config/stellar`), not in the repository.

## Rate-limit observation (HARD-03, 2026-12-27)

Responses from both `horizon-testnet.stellar.org` and `horizon.stellar.org` carried no rate-limit or Retry-After headers. 100 sequential requests to one Testnet payments endpoint (15.5 s, one connection) all returned HTTP 200; no 429 was seen. This is one burst from one machine on one day: it does not establish a limit, and a busier moment or a different client address could behave differently. The client therefore retries HTTP 429/5xx, timeouts and connection errors up to 3 times (0.5 s, 1 s, 2 s, or a numeric Retry-After, capped at 10 s) and then raises, so the analysis ends partial or failed.
