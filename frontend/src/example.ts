/**
 * A real analysis run on Stellar Testnet (controlled_target v0.1.0). The target is a test account that we
 * funded and paid ourselves, not a merchant. Testnet is reset periodically: after a reset, create a new
 * run and replace every value here together.
 */
export const EXAMPLE = {
  target: "GAALBOTQMOI5ITN2TOKDYXFSG2V74LJUNH622FMUQAGP7CCRZZF54O5A",
  start: "2026-12-27T00:00",
  end: "2026-12-28T00:00",
  lockDays: "7",
  baseFee: "100",
  ratePct: "5",
  volumeStroops: 957_500_000,
  payments: 5,
  payerAddresses: 3,
  estimateStroops: 552_490,
};
