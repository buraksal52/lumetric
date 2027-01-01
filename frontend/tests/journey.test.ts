import assert from "node:assert/strict";
import test from "node:test";
import type { Operation } from "../src/api/client.ts";
import type { Item } from "../src/copy.ts";
import { discScale } from "../src/journey/scale.ts";
import { columnDiscs, columnsOf, discText, paymentsOf, stepsOf } from "../src/journey/story.ts";

const XLM = 10_000_000;
const op = (i: number, xlm: number, payer = `GPAYER${i % 3}`): Operation => ({
  operation_id: `op${i}`, transaction_hash: `t${i}`, created_at: `2026-12-27T21:${String(i % 60).padStart(2, "0")}:00Z`, payer,
  amount_stroops: Math.round(xlm * XLM), source_url: null,
});
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9 * Math.max(1, Math.abs(b)), `${a} != ${b}`);
const item = (key: string, over: Partial<Item> = {}) => ({ key, state: "present", flagged: true, ...over }) as Item;
const sum = (list: { amount: number }[]) => list.reduce((s, x) => s + x.amount, 0);

test("disc area is proportional to XLM for payments, cost and reward on one scale", () => {
  const values = [10, 40, 15.25, 25, 5.5], cost = 0.055249, reward = 100;
  for (const mode of ["pile", "time", "payers"] as const) {
    for (const [width, floor] of [[640, 600], [380, 330]]) {
      const s = discScale({ mode, values, columns: [[10, 5.5], [40], [15.25, 25]], cost, reward, width, floor });
      assert.ok(s.k > 0);
      const area = (v: number) => Math.PI * s.radius(v) ** 2;
      const perXlm = area(values[0]) / values[0];
      for (const v of [...values, cost, reward]) near(area(v) / v, perXlm);
    }
  }
});

test("the cost dot is never enlarged", () => {
  const s = discScale({ mode: "pile", values: [500_000], cost: 0.01, reward: null, width: 600, floor: 600 });
  near(s.radius(0.01), s.radius(500_000) * Math.sqrt(0.01 / 500_000));
  assert.ok(s.radius(0.01) < 1);
});

test("one payment: one disc, one column", () => {
  const ops = [op(0, 7)];
  assert.equal(paymentsOf(ops).length, 1);
  assert.equal(columnsOf(ops).length, 1);
  const steps = stepsOf({ items: [item("concentration")], ops, values: {} });
  assert.deepEqual(steps.map((s) => s.title), ["One address sent all of the volume"]);
});

test("five payments: one step for each finding with a layout, in order", () => {
  const ops = [op(0, 25, "GA"), op(1, 40.5, "GB"), op(2, 10, "GC"), op(3, 15, "GA"), op(4, 5.25, "GB")];
  const steps = stepsOf({
    items: [item("concentration"), item("creator"), item("payment_regularity")], ops,
    values: {
      payment_regularity: { shortest_gap_seconds: 5, longest_gap_seconds: 5, mean_gap_seconds: "5" },
      shared_funder: { accounts_created: 3, payers_with_observed_funder: 3, funder: "GF" },
    },
  });
  assert.deepEqual(steps.map((s) => s.kind), ["time", "creator", "share"]);
  assert.equal(steps[0].title, "They arrived exactly 5 seconds apart");
  assert.equal(steps[1].title, "One account created all 3 payers");
  assert.equal(steps[2].title, "Two of them sent 89% of the volume");
  assert.match(steps[2].lead, /alone sent 47%/);
});

test("500 payments: 39 largest and one disc for the rest, five payer columns, nothing lost", () => {
  const ops = Array.from({ length: 500 }, (_, i) => op(i, 1 + (i % 97), `GP${i % 9}`));
  const total = ops.reduce((s, o) => s + o.amount_stroops, 0);
  const discs = paymentsOf(ops);
  assert.equal(discs.length, 40);
  assert.equal(discs[39].count, 461);
  assert.equal(sum(discs), total);
  assert.ok(Math.min(...discs.slice(0, 39).map((d) => d.amount)) >= 89 * XLM);
  const columns = columnsOf(ops);
  assert.deepEqual([columns.length, columns[4].label, columns[4].payers.length], [5, "Others", 5]);
  assert.equal(sum(columns), total);
  const parts = columnDiscs(ops, columns);
  assert.equal(sum(parts), total);
  assert.equal(parts.reduce((n, p) => n + p.count, 0), 500);
  columns.forEach((c, i) => assert.equal(sum(parts.filter((p) => p.column === i)), c.amount));
});

test("no findings: one step that says so, without hiding other flagged checks", () => {
  const ops = [op(0, 1), op(1, 2)];
  const quiet = stepsOf({ items: [item("concentration", { state: "not_seen", flagged: false })], ops, values: {} });
  assert.deepEqual(quiet.map((s) => s.kind), ["none"]);
  assert.match(quiet[0].lead, /does not show the activity is genuine/);
  const other = stepsOf({ items: [item("self")], ops, values: {} });
  assert.match(other[0].lead, /^One other check is worth a look in Payments/);
});

test("no payments: nothing to draw", () => {
  assert.deepEqual(paymentsOf([]), []);
  assert.deepEqual(columnsOf([]), []);
  assert.equal(discScale({ mode: "pile", values: [], cost: null, reward: null, width: 600, floor: 500 }).k, 0);
});

test("no cost estimate: payments keep a finite scale", () => {
  for (const mode of ["pile", "time"] as const) {
    const s = discScale({ mode, values: [3, 9], cost: null, reward: null, width: 600, floor: 500 });
    assert.ok(Number.isFinite(s.k) && s.k > 0);
    assert.equal(s.lane, 0);
  }
});

test("the merged disc beside the time row does not shrink the row's scale more than the floor requires", () => {
  const values = Array.from({ length: 39 }, () => 97);
  const withRest = discScale({ mode: "time", values, aside: 22_000, cost: null, reward: null, width: 600, floor: 600 });
  assert.ok(withRest.radius(97) > 5);
  assert.ok(2 * withRest.radius(22_000) <= 600 * 0.33);
});

test("disc labels stay short", () => {
  assert.deepEqual([discText(40 * XLM), discText(15.25 * XLM), discText(25_000 * XLM), discText(552_490)], ["40", "15.25", "25k", "0.055"]);
});
