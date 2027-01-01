import test from "node:test";
import assert from "node:assert/strict";
import { mergeChecks, plain, routePart, roundXlm, shift, times, xlm } from "../src/copy.ts";
import type { Finding, Findings, Signal, Signals } from "../src/api/client.ts";

test("decimal shifting and XLM amounts are exact", () => {
  assert.equal(shift("0.05", 2), "5");
  assert.equal(shift("5", -2), "0.05");
  assert.equal(shift("1", 2), "100");
  assert.equal(xlm(552490), "0.055249 XLM");
  assert.equal(xlm("5770.13"), "0.000577013 XLM");
  assert.equal(roundXlm(552490), "0.055 XLM");
  assert.equal(roundXlm(957500000), "95.75 XLM");
  assert.equal(roundXlm(0), "0 XLM");
  assert.equal(times(5_000_000_000, 552490), "9,050");
  assert.equal(times(552490, 552490), "1");
  assert.equal(times(100, 0), null);
});

test("plain() removes raw names, stroops and (s) forms", () => {
  assert.equal(plain("957500000 stroops to fee_account"), "95.75 XLM to fee-paying account");
  assert.equal(plain("1 payment(s) from 3 payer address(es)"), "1 payment from 3 payer addresses");
  assert.equal(plain("account_acquisition not provided"), "Cost of new payer accounts not provided");
});

const finding = (id: string, flagged: boolean, values: Finding["values"]): Finding =>
  ({ id, glossary: id, flagged, category: "Concentration", visible_by_default: true, text: `${id} text`, values, evidence: ["relationships.edges"] });
const signal = (id: string, pattern_present: boolean, values: Record<string, unknown>, status: Signal["status"] = "ok"): Signal =>
  ({ id, glossary: id, title: id, status, pattern_present, text: `${id} text`, values, evidence: ["observations.operations"] });

test("duplicate findings and signals become one item and the flagged wording wins", () => {
  const values = { payers: 3, top_payer_share_percent: "47%", top3_share_percent: "100%", hhi: 4137 };
  const findings = {
    thresholds: { high_top_payer_share: "0.5" },
    findings: [finding("activity_overview", false, { distinct_payers: 3 }), finding("payer_concentration", true, values), finding("top_payer_share", false, { share_percent: "47%" })],
  } as unknown as Findings;
  const signals = { thresholds: { hhi_min: "2500" }, signals: [signal("payer_concentration", true, values), signal("payer_turnover", false, {}, "too_few_payments")] } as unknown as Signals;
  const items = mergeChecks(findings, signals);
  assert.deepEqual(items.map((i) => [i.key, i.state, i.flagged]), [["concentration", "present", true], ["payer_turnover", "no_data", false]]);
  assert.equal(items[0].title, "Three addresses sent all of the volume");
  assert.match(items[0].rule!, /2,500 or more.*4,137.*\(50%\) was not met/);
});

test("old section names open the tab that holds them now", () => {
  assert.deepEqual(routePart(undefined), { tab: "overview", section: null });
  assert.deepEqual(routePart("trace"), { tab: "evidence", section: "trace" });
  assert.deepEqual(routePart("flow"), { tab: "payments", section: "flow" });
  assert.deepEqual(routePart("cost"), { tab: "cost", section: null });
  assert.deepEqual(routePart("decision"), { tab: "cost", section: "decision" });
  assert.deepEqual(routePart("covers"), { tab: "evidence", section: "covers" });
  assert.deepEqual(routePart("nonsense"), { tab: "overview", section: null });
});
