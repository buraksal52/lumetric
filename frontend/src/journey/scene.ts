// Turns an analysis (or the example) into what the stage shows.
import type { Analysis, Operation } from "../api/client.ts";
import { count, roundXlm } from "../copy.ts";
import { EXAMPLE, EXAMPLE_PAYMENTS } from "../example.ts";
import { assetLabel, short, units } from "../format.ts";
import type { Scene, SceneDisc } from "./engine.ts";
import { columnDiscs, columnsOf, discText, paymentsOf, sharePercent, type Payment, type Step } from "./story.ts";

const STROOPS = 1e7;
export const unitOf = (rec: Analysis) => assetLabel(rec.request.asset.type === "native" ? "native" : `${rec.request.asset.code}:${rec.request.asset.issuer}`);

/** XLM for one unit of the payment asset; null when no rate was given, so amounts cannot share the XLM scale. */
export function rateOf(rec: Analysis): number | null {
  if (rec.request.asset.type === "native") return 1;
  const c = rec.result?.scenario?.cost_parameters.conversion as { xlm_per_asset_unit?: string } | undefined;
  return c?.xlm_per_asset_unit ? Number(c.xlm_per_asset_unit) : null;
}

export function toDisc(p: Payment & { column?: number; from?: string }, unit: string, rate: number): SceneDisc {
  const amount = `${units(p.amount)} ${unit}`;
  const more = p.count > 1 || p.id.startsWith("rest");
  return {
    id: p.id, amount: (p.amount / STROOPS) * rate, column: p.column, from: p.from,
    text: more ? `+${p.count.toLocaleString("en-US")} more` : discText(p.amount),
    tip: more ? `${count(p.count, "smaller payment")}, ${amount} together` : `${amount} from ${short(p.payer ?? "")}`,
  };
}

const costOf = (stroops: number) => ({ amount: stroops / STROOPS, stroops, format: roundXlm });

export const exampleScene = (): Scene => ({
  mode: "pile",
  discs: EXAMPLE_PAYMENTS.map((p) => ({ id: p.id, amount: p.amount / STROOPS, text: discText(p.amount), tip: `${units(p.amount)} XLM from ${p.payer}…` })),
  cost: costOf(EXAMPLE.estimateStroops),
  reward: null,
});

export function resultScene(rec: Analysis, step: Step | { kind: "answer" | "reward" | "end" }, cost: number | null, reward: number): Scene {
  const ops: Operation[] = rec.result?.observations?.operations ?? [];
  const unit = unitOf(rec), rate = rateOf(rec), k = rate ?? 1;
  const base = { cost: cost === null || rate === null ? null : costOf(cost), reward: null };
  if (step.kind === "creator" || step.kind === "share") {
    const columns = columnsOf(ops);
    const discs = columnDiscs(ops, columns).map((d) => toDisc(d, unit, k));
    const volume = ops.reduce((s, o) => s + o.amount_stroops, 0);
    const made = new Set((rec.result?.relationships?.funders ?? []).filter((f) => step.kind === "creator" && f.funder === step.funder).map((f) => f.account));
    return {
      ...base, mode: "payers", discs, hub: step.kind === "creator" ? "One creator" : undefined,
      columns: columns.map((c) => ({ label: c.label, share: sharePercent(c.amount, volume), linked: c.payers.some((p) => made.has(p)) })),
    };
  }
  return {
    ...base,
    mode: step.kind === "time" ? "time" : "pile",
    gap: step.kind === "time" ? step.gap : undefined,
    discs: paymentsOf(ops).map((p) => toDisc(p, unit, k)),
    reward: (step.kind === "reward" || step.kind === "end") && reward > 0 && base.cost ? { amount: reward, text: discText(reward * STROOPS) } : null,
  };
}

/** The text equivalent of the canvas. */
export function describeScene(s: Scene, unit: string, rate: number | null): string {
  if (!s.discs.length && !s.cost) return "No discs yet.";
  const list = s.discs.slice(0, 40).map((d) => d.tip).join("; ");
  const cost = s.cost ? ` Estimated cost to reproduce them: ${roundXlm(s.cost.stroops)}.` : "";
  const reward = s.reward ? ` Reward: ${s.reward.text} XLM.` : "";
  const shares = s.columns && !s.hub ? ` Shares of the volume: ${s.columns.map((c) => `${c.label} ${c.share}%`).join(", ")}.` : "";
  const timing = s.gap ? ` Shown in time order, ${s.gap} apart.` : "";
  const creator = s.hub ? ` One creator account is linked to ${s.columns?.filter((c) => c.linked).map((c) => c.label).join(", ")}.` : "";
  const scale = rate === null && unit !== "XLM" ? " No conversion rate was given, so cost is not drawn." : "";
  return `Discs with areas drawn to scale. Payments: ${list || "none"}.${cost}${reward}${timing}${shares}${creator}${scale}`;
}
