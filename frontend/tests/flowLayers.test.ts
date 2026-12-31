import test from "node:test";
import assert from "node:assert/strict";
import { splitSent } from "../src/flowLayers.ts";

const o = (id: string, to: string, amt = 1) => ({ operation_id: id, recipient: to, amount_stroops: amt, source_url: null });

test("payments the target sent are split into drawn payers, undrawn payers and other addresses, never double counted", () => {
  const sent = [o("1", "A"), o("2", "A"), o("3", "B"), o("4", "X"), o("5", "Y")];
  const { back, others, hiddenPayerReturns } = splitSent(sent, new Set(["A"]), new Set(["A", "B"]));
  assert.deepEqual([...back.keys()], ["A"]);
  assert.equal(back.get("A")!.length, 2);
  assert.equal(hiddenPayerReturns, 1);            // B paid the target but is not drawn
  assert.deepEqual(others.map((x) => x.operation_id), ["4", "5"]);
  assert.equal(back.get("A")!.length + hiddenPayerReturns + others.length, sent.length);
});

test("nothing sent gives empty layers, not an invented return", () => {
  const r = splitSent([], new Set(["A"]), new Set(["A"]));
  assert.equal(r.back.size, 0); assert.equal(r.others.length, 0); assert.equal(r.hiddenPayerReturns, 0);
});
