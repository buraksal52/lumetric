import test from "node:test";
import assert from "node:assert/strict";
import { groupSmallest, layout, markBits, pack, radius } from "../src/scale.ts";

const close = (a: number, b: number) => assert.ok(Math.abs(a / b - 1) < 1e-9, `${a} != ${b}`);

/** Every circle in a layout has r² / amount = k², so areas are proportional to amounts. */
function areasMatch(amounts: number[], cost: number | null, reward: number | null) {
  const out = layout(pack(amounts.map(radius)), cost, reward, 360, 200);
  assert.ok(out.k > 0);
  amounts.forEach((a, i) => close(out.dots[i].r ** 2 / a, out.k ** 2));
  if (cost !== null) close(out.cost!.r ** 2 / cost, out.k ** 2);
  if (reward !== null) close(out.reward!.r ** 2 / reward, out.k ** 2);
  for (const c of [...out.dots, out.cost, out.reward]) if (c) assert.ok(c.x - c.r >= -1e-6 && c.x + c.r <= 360 + 1e-6 && c.y - c.r >= -1e-6 && c.y + c.r <= 200 + 1e-6, "inside the box");
  return out;
}

test("circle areas are proportional to amounts, including extreme ratios", () => {
  areasMatch([457_500_000, 400_000_000, 100_000_000], 552_490, null);
  areasMatch([10_000_000], 10_000_000, null);
  const tiny = areasMatch([957_500_000], 1, 5_000_000_000);
  assert.ok(tiny.cost!.r < 0.01, "a very small cost is never enlarged");
  areasMatch([1, 1_000_000_000_000_000], 1, 1);
  areasMatch([100, 200, 300], null, null);
});

test("the reward rescales the whole drawing and a doubled amount doubles the area", () => {
  const without = areasMatch([100_000_000, 200_000_000], 50_000, null);
  const withReward = areasMatch([100_000_000, 200_000_000], 50_000, 100_000_000_000);
  assert.ok(withReward.k < without.k);
  close(without.dots[1].r ** 2, 2 * without.dots[0].r ** 2);
});

test("packed circles do not overlap, for 1, 5 and 60", () => {
  for (const n of [1, 5, 60]) {
    const p = pack(Array.from({ length: n }, (_, i) => radius(1 + ((i * 37) % 11))));
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) assert.ok(Math.hypot(p[i].x - p[j].x, p[i].y - p[j].y) >= p[i].r + p[j].r - 1e-9);
  }
});

test("over 60 payments the smallest become one circle with their summed area", () => {
  const values = Array.from({ length: 500 }, (_, i) => i + 1);
  const { kept, rest } = groupSmallest(values, (v) => v);
  assert.equal(kept.length, 59);
  assert.equal(rest!.count, 441);
  assert.equal(rest!.total + kept.reduce((a, b) => a + b, 0), values.reduce((a, b) => a + b, 0));
  assert.ok(Math.min(...kept) > 441);
  assert.equal(groupSmallest(values.slice(0, 60), (v) => v).rest, null);
});

test("the address mark is stable and differs between addresses", () => {
  assert.deepEqual(markBits("GABC"), markBits("GABC"));
  assert.notDeepEqual(markBits("GABC"), markBits("GABD"));
  assert.equal(markBits("GABC").length, 25);
});
