import test from "node:test";
import assert from "node:assert/strict";
import { filterEntries, groupEntries } from "../src/glossaryView.ts";
import type { GlossaryEntry } from "../src/api/client.ts";

const e = (label: string, group: GlossaryEntry["group"], short: string, not_mean = "n"): GlossaryEntry =>
  ({ label, group, short, why: "w", measures: "m", calculated: "c", read: "r", not_mean });
const entries = {
  volume: e("Volume", "observed", "Amount that arrived."),
  lock_days: e("Lock days", "assumed", "Days the money is tied up."),
  grant_ratio: e("Ratio", "decision", "Cost over reward."),
  stroop: e("Stroop", "observed", "Smallest unit of XLM.", "Not a price."),
};

test("search matches every word in any text field, ignoring case", () => {
  assert.deepEqual(filterEntries(entries, "").map(([k]) => k), ["volume", "lock_days", "grant_ratio", "stroop"]);
  assert.deepEqual(filterEntries(entries, "LOCK").map(([k]) => k), ["lock_days"]);
  assert.deepEqual(filterEntries(entries, "smallest unit").map(([k]) => k), ["stroop"]);
  assert.deepEqual(filterEntries(entries, "not a price").map(([k]) => k), ["stroop"]);
  assert.deepEqual(filterEntries(entries, "lock zzz"), []);
});

test("entries are grouped Observed, Assumed, Decision and empty groups are dropped", () => {
  const g = groupEntries(filterEntries(entries, ""));
  assert.deepEqual(g.map((x) => x.group), ["observed", "assumed", "decision"]);
  assert.deepEqual(g[0].rows.map(([k]) => k), ["volume", "stroop"]);
  assert.deepEqual(groupEntries(filterEntries(entries, "lock")).map((x) => x.group), ["assumed"]);
});
