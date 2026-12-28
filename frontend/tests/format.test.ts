import test from "node:test";
import assert from "node:assert/strict";
import { addressError, grantRatio, toStroops, units } from "../src/format.ts";

test("stroop formatting and parsing are exact", () => {
  assert.equal(units(64927), "0.0064927");
  assert.equal(units(40_000_000), "4");
  assert.equal(units(null), "unknown");
  assert.equal(toStroops("1.0000001"), 10_000_001n);
  assert.equal(toStroops("-1"), null);
  assert.equal(toStroops("1.00000001"), null);
});

test("zero reward is rejected", () => {
  const r = grantRatio(100, "0", "XLM", "");
  assert.ok(!r.ok && /greater than zero/.test(r.reason));
});

test("a different unit needs an explicit rate", () => {
  assert.ok(!grantRatio(100, "500", "USDC", "").ok);
  const r = grantRatio(10_000_000, "5", "USDC", "2");
  assert.ok(r.ok && r.percent === "10.0000%");
});

test("missing estimate gives no ratio", () => {
  assert.ok(!grantRatio(null, "5", "XLM", "").ok);
});

test("address shape check", () => {
  assert.equal(addressError("GAALBOTQMOI5ITN2TOKDYXFSG2V74LJUNH622FMUQAGP7CCRZZF54O5A"), "");
  assert.match(addressError(""), /Enter a Stellar address/);
  assert.match(addressError("GABC"), /not a Stellar address/);
});
