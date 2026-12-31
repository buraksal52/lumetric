import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

test("the page's copy of the recorded Soroban run is the repository record, with full transaction hashes", () => {
  const page = readFileSync(new URL("../src/data/soroban_testnet.json", import.meta.url), "utf8");
  const repo = readFileSync(new URL("../../demo/records/soroban_testnet.json", import.meta.url), "utf8");
  assert.equal(page, repo);
  const rec = JSON.parse(page);
  assert.equal(rec.network, "testnet");
  assert.ok(rec.transactions.length >= 3);
  for (const t of rec.transactions) assert.match(t.hash, /^[0-9a-f]{64}$/);   // linkable, not abbreviated
  assert.match(rec.contract_id, /^C[A-Z2-7]{55}$/);
});
