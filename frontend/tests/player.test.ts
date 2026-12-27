import test from "node:test";
import assert from "node:assert/strict";
import { clampStep } from "../src/player.ts";

test("stepping stays inside the plan", () => {
  assert.equal(clampStep(-1, 4), 0);
  assert.equal(clampStep(2, 4), 2);
  assert.equal(clampStep(9, 4), 3);
  assert.equal(clampStep(0, 0), -1);
});
