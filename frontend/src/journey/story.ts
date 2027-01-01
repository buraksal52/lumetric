// What the stage and the story show, derived from one stored analysis. Nothing here changes a calculation.
import type { Operation } from "../api/client.ts";
import type { Item } from "../copy.ts";
import { short } from "../format.ts";

export const MAX_DISCS = 40;
export const MAX_COLUMNS = 5;
const STROOPS = 1e7;

export type Payment = {
  id: string;
  /** stroops of the payment asset */
  amount: number;
  payer: string | null;
  time: string | null;
  /** how many payments this disc stands for */
  count: number;
};

export type Column = { key: string; label: string; amount: number; payers: string[] };

/** At most 40 discs: the largest 39 in time order, then one disc for all the others. */
export function discsOf(ops: Operation[]): { kept: Operation[]; rest: Operation[] } {
  if (ops.length <= MAX_DISCS) return { kept: ops, rest: [] };
  const bySize = [...ops].sort((a, b) => b.amount_stroops - a.amount_stroops);
  const keep = new Set(bySize.slice(0, MAX_DISCS - 1).map((o) => o.operation_id));
  return { kept: ops.filter((o) => keep.has(o.operation_id)), rest: ops.filter((o) => !keep.has(o.operation_id)) };
}

const total = (ops: Operation[]) => ops.reduce((s, o) => s + o.amount_stroops, 0);

export function paymentsOf(ops: Operation[]): Payment[] {
  const { kept, rest } = discsOf(ops);
  const out: Payment[] = kept.map((o) => ({ id: o.operation_id, amount: o.amount_stroops, payer: o.payer, time: o.created_at, count: 1 }));
  if (rest.length) out.push({ id: "rest", amount: total(rest), payer: null, time: null, count: rest.length });
  return out;
}

/** One column per payer address, largest first. More than five payers: the top four and "Others". */
export function columnsOf(ops: Operation[]): Column[] {
  const sums = new Map<string, number>();
  for (const o of ops) sums.set(o.payer, (sums.get(o.payer) ?? 0) + o.amount_stroops);
  const sorted = [...sums].sort((a, b) => b[1] - a[1]);
  const top = sorted.length > MAX_COLUMNS ? sorted.slice(0, MAX_COLUMNS - 1) : sorted;
  const others = sorted.slice(top.length);
  const out: Column[] = top.map(([payer, amount]) => ({ key: payer, label: short(payer), amount, payers: [payer] }));
  if (others.length) out.push({ key: "others", label: "Others", amount: others.reduce((s, [, a]) => s + a, 0), payers: others.map(([p]) => p) });
  return out;
}

export type ColumnDisc = Payment & { column: number; from?: string };

/** The same discs placed in payer columns. The merged disc splits into one part per column, so every column stays exact. */
export function columnDiscs(ops: Operation[], columns: Column[]): ColumnDisc[] {
  const of = new Map(columns.flatMap((c, i) => c.payers.map((p) => [p, i] as const)));
  const { kept, rest } = discsOf(ops);
  const out: ColumnDisc[] = kept.map((o) => ({ id: o.operation_id, amount: o.amount_stroops, payer: o.payer, time: o.created_at, count: 1, column: of.get(o.payer)! }));
  columns.forEach((_, i) => {
    const mine = rest.filter((o) => of.get(o.payer) === i);
    if (mine.length) out.push({ id: `rest:${i}`, amount: total(mine), payer: null, time: null, count: mine.length, column: i, from: "rest" });
  });
  return out;
}

export const sharePercent = (part: number, whole: number) => (whole ? Number((BigInt(part) * 100n) / BigInt(whole)) : 0);

/** A short number for the inside of a disc. The exact amount is in the tooltip and the Payments table. */
export function discText(stroops: number): string {
  const n = stroops / STROOPS;
  if (n >= 1e9) return `${+(n / 1e9).toFixed(1)}B`;
  if (n >= 1e6) return `${+(n / 1e6).toFixed(1)}M`;
  if (n >= 1e4) return `${+(n / 1e3).toFixed(1)}k`;
  if (n >= 100) return Math.round(n).toLocaleString("en-US");
  if (n >= 1) return String(+n.toFixed(2));
  return String(+n.toPrecision(2));
}

export function duration(seconds: number): string {
  const f = (n: number) => +n.toFixed(n < 10 ? 1 : 0);
  if (seconds < 120) return `${f(seconds)} s`;
  if (seconds < 7200) return `${f(seconds / 60)} min`;
  if (seconds < 172800) return `${f(seconds / 3600)} h`;
  return `${f(seconds / 86400)} days`;
}

const words = (seconds: number) => {
  const [n, u] = duration(seconds).split(" ");
  const full: Record<string, string> = { s: "second", min: "minute", h: "hour", days: "day" };
  return `${n} ${full[u]}${n === "1" ? "" : "s"}`;
};

export type Step =
  | { kind: "time"; title: string; lead: string; gap: string }
  | { kind: "creator"; title: string; lead: string; funder: string }
  | { kind: "share"; title: string; lead: string }
  | { kind: "none"; title: string; lead: string };

export type StoryInput = {
  items: Item[];
  ops: Operation[];
  /** merged values of the findings and signals, by id */
  values: Record<string, Record<string, unknown>>;
};

const NUMBER = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
const spell = (n: number) => NUMBER[n] ?? n.toLocaleString("en-US");

/** One step per finding that has a disc layout; with none, one step that says so. */
export function stepsOf({ items, ops, values }: StoryInput): Step[] {
  const found = (key: string) => items.find((i) => i.key === key && (i.flagged || i.state === "present"));
  const columns = columnsOf(ops);
  const payers = columns.reduce((s, c) => s + c.payers.length, 0);
  const steps: Step[] = [];

  const timing = values.payment_regularity;
  if (found("payment_regularity") && timing && ops.length > 1) {
    const lo = Number(timing.shortest_gap_seconds), hi = Number(timing.longest_gap_seconds), mean = Number(timing.mean_gap_seconds);
    const exact = lo === hi;
    steps.push({
      kind: "time",
      title: exact ? `They arrived exactly ${words(lo)} apart` : `They arrived about every ${words(mean)}`,
      lead: `People rarely pay on a fixed beat. Scripts often do. ${ops.length < 10 ? `With only ${ops.length} payments, it could still be chance.` : "Some honest services also pay on a schedule."}`,
      gap: exact ? duration(lo) : `~${duration(mean)}`,
    });
  }

  const creator = values.shared_funder;
  if (found("creator") && creator) {
    const k = Number(creator.accounts_created), known = Number(creator.payers_with_observed_funder);
    const who = k === payers && k === 2 ? "both payers" : k === payers ? `all ${k} payers` : `${k} of the ${payers} payers`;
    const unknown = payers - known;
    steps.push({
      kind: "creator",
      title: `One account created ${who}`,
      lead: `That links them, but it does not prove that one person controls them. Exchanges and apps create accounts for others too.${unknown > 0 ? ` The creator of ${unknown === 1 ? "one payer" : `${unknown} payers`} could not be established.` : ""}`,
      funder: String(creator.funder),
    });
  }

  if (found("concentration") && columns.length) {
    const volume = total(ops);
    const named = columns.filter((c) => c.key !== "others");
    const first = sharePercent(named[0].amount, volume);
    const two = sharePercent((named[0].amount) + (named[1]?.amount ?? 0), volume);
    const title = payers === 1 ? "One address sent all of the volume"
      : payers === 2 ? `The larger of the two sent ${first}% of the volume`
        : `Two of them sent ${two}% of the volume`;
    steps.push({
      kind: "share",
      title,
      lead: `${payers === 1 ? "No other address paid in this period." : `The largest payer alone sent ${first}%.`} Real demand usually comes from more places, but a young project can look like this too.`,
    });
  }

  if (!steps.length) {
    const other = items.filter((i) => i.flagged).length;
    const tooFew = items.some((i) => i.state === "no_data");
    steps.push({
      kind: "none",
      title: "Nothing unusual in timing, creators or shares",
      lead: `${other ? `${other === 1 ? "One other check is" : `${spell(other).replace(/^./, (c) => c.toUpperCase())} other checks are`} worth a look in Payments.` : "No check was flagged. That does not show the activity is genuine."}${tooFew ? " Some checks have too little data to tell." : ""}`,
    });
  }
  return steps;
}
