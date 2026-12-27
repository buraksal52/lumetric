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
