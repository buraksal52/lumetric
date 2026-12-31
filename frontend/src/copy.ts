// Plain-language text for the result page, generated from API values. Nothing here changes a calculation.
import type { Confidence, Finding, Findings, Signal, Signals, SourceRefs } from "./api/client.ts";
import { short, units } from "./format.ts";

const STROOPS = 10_000_000n;

/** Move the decimal point of a plain decimal string. shift("0.05", 2) = "5". */
export function shift(value: string, places: number): string {
  const m = /^(-?)(\d*)(?:\.(\d*))?$/.exec(value.trim());
  if (!m || (!m[2] && !m[3])) return value;
  const [, sign, whole, frac = ""] = m;
  const digits = whole + frac;
  let point = whole.length + places;
  let d = digits;
  if (point <= 0) { d = "0".repeat(1 - point) + d; point = 1; }
  if (point > d.length) d += "0".repeat(point - d.length);
  const w = d.slice(0, point).replace(/^0+(?=\d)/, "");
  const f = d.slice(point).replace(/0+$/, "");
  return sign + w + (f ? "." + f : "");
}
export const percent = (fraction: string) => `${shift(fraction, 2)}%`;

export const count = (n: number, one: string, many = `${one}s`) => `${n.toLocaleString("en-US")} ${n === 1 ? one : many}`;
export const addresses = (n: number) => count(n, "address", "addresses");

/** Stroops (possibly with decimals, as the per-unit costs have) as an exact XLM amount. */
export function xlm(stroops: number | string): string {
  const s = String(stroops).replace(/,/g, "");
  if (/^-?\d+$/.test(s)) return `${units(Number(s))} XLM`;
  return `${shift(s, -7)} XLM`;
}

/** Rounded XLM for the Overview: two decimals from 1 XLM up, two significant digits below it. */
export function roundXlm(stroops: number): string {
  const v = BigInt(Math.trunc(stroops));
  const abs = v < 0n ? -v : v;
  const step = abs >= STROOPS ? STROOPS / 100n : 10n ** BigInt(Math.max(String(abs).length - 2, 0));
  const r = ((abs + step / 2n) / step) * step;
  return `${units(Number(v < 0n ? -r : r))} XLM`;
}

/** "reward is about N times the estimate", with exact integer arithmetic. */
export function times(reward: number, estimate: number): string | null {
  if (estimate <= 0) return null;
  const e = BigInt(estimate);
  const hundredths = (BigInt(reward) * 100n + e / 2n) / e;
  if (hundredths >= 1000n) return ((hundredths + 50n) / 100n).toLocaleString("en-US");
  if (hundredths === 0n) return "less than 0.01";
  return shift(String(hundredths >= 100n ? ((hundredths + 5n) / 10n) * 10n : hundredths), -2);
}

const NAMES: Record<string, string> = {
  base_fee_stroops_per_operation: "fee per operation", annual_opportunity_rate: "annual rate", annual_rate: "annual rate",
  other_nonrecoverable_stroops: "other spending", other_nonrecoverable: "other spending",
  external_service_stroops: "external services", external_service: "external services",
  account_acquisition_stroops_per_account: "cost per new payer account", account_acquisition_stroops: "cost of new payer accounts",
  account_acquisition: "cost of new payer accounts", transaction_fees: "network fees", capital_opportunity_cost: "cost of locking funds",
  locked_capital_stroops: "locked funds", locked_capital: "locked funds", lock_days: "days locked", total_operations: "operations",
  payer_accounts: "payer accounts", xlm_per_asset_unit: "XLM per unit", base_reserve_stroops: "base reserve",
  fee_account: "fee-paying account", fee_charged_stroops: "fee charged", create_account: "account creation",
  in_asset_stroops_exact: "amount in the payment asset", xlm_stroops_exact: "amount in XLM", lump_sum_stroops: "lump sum",
  self_payments: "self-payments", relationships_edges: "payer links",
};

/** A readable label for a raw field or code name. */
export const label = (name: string) => NAMES[name] ?? name.replace(/_/g, " ");

/** Make a backend sentence readable: stroops become XLM, raw names become labels, "(s)" becomes a real plural. */
export function plain(text: string): string {
  const rawStart = /^[a-z]+(?:_[a-z]+)+\b/.test(text);
  let out = text.replace(/(-?\d[\d,]*(?:\.\d+)?) stroops/g, (_, n: string) => xlm(n));
  out = out.replace(/\b[a-z]+(?:_[a-z]+)+\b/g, (m) => label(m));
  out = out.replace(/\(s\)|\(es\)/g, (suffix, at: number) => {
    const before = out.slice(0, at).match(/\d[\d,]*/g);
    return before && before[before.length - 1] === "1" ? "" : suffix.slice(1, -1);
  });
  return rawStart || /^(other spending|external services|cost of )/.test(out) ? out.charAt(0).toUpperCase() + out.slice(1) : out;
}

const WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"];
const spelled = (n: number) => WORDS[n] ?? String(n);
const num = (v: unknown) => Number(String(v ?? "").replace(/[%,]/g, ""));
const stamp = (iso: string) => `${iso.slice(0, 10)} ${iso.slice(11, 19)} UTC`;

export type ItemState = "present" | "not_seen" | "no_data";
export type Item = {
  key: string; state: ItemState; flagged: boolean; title: string; sentence: string; rule: string | null;
  category: string | null; glossary: string | null; raw: string[]; evidence: string[]; refs: SourceRefs | null;
};

const KEY: Record<string, string> = {
  shared_funder: "creator", payer_clusters: "creator", top_payer_share: "concentration", payer_concentration: "concentration",
  self_payment_share: "self", busiest_day_share: "day",
};

type Src = { id: string; values: Record<string, unknown>; text: string };

/** Title and one sentence for a check that found (or looked for) something, from its values. */
function describe(s: Src, present: boolean, payers: number): { title: string; sentence: string } {
  const v = s.values;
  const fallback = (title: string) => ({ title, sentence: plain(s.text) });
  switch (s.id) {
    case "shared_funder": {
      const k = num(v.accounts_created), known = num(v.payers_with_observed_funder);
      const title = k === payers && k === known
        ? `All ${k} payers were created by the same account` : `${k} of ${count(known, "payer")} were created by the same account`;
      return { title, sentence: known < payers ? `The creator of ${addresses(payers - known)} could not be established.` : `The creator is ${short(String(v.funder))}.` };
    }
    case "payer_clusters": {
      const clusters = (v.clusters ?? []) as { creator: string; payer_addresses: string[] }[];
      if (!clusters.length) return { title: "No two payers share a creator", sentence: plain(s.text) };
      const k = Math.max(...clusters.map((c) => c.payer_addresses.length));
      return { title: k === payers ? `All ${k} payers were created by the same account` : `${k} payers were created by the same account`, sentence: plain(s.text) };
    }
    case "payer_concentration": {
      if (!present) return { title: "Volume is spread over many payers", sentence: `The largest payer sent ${v.top_payer_share_percent} of the volume.` };
      const n = num(v.payers);
      const title = n === 1 ? "One address sent all of the volume"
        : n <= 3 ? `${spelled(n)} addresses sent all of the volume` : `The three largest addresses sent ${v.top3_share_percent} of the volume`;
      return { title, sentence: n === 1 ? "No other address paid in this period." : `The largest one sent ${v.top_payer_share_percent}.` };
    }
    case "top_payer_share":
      return { title: `One address sent ${v.share_percent} of the volume`, sentence: `It is the largest of ${addresses(payers)}.` };
    case "payment_regularity": {
      const lo = num(v.shortest_gap_seconds), hi = num(v.longest_gap_seconds), mean = Number(v.mean_gap_seconds);
      const title = !present ? "Time between payments varies"
        : lo === hi ? `Payments arrived exactly ${count(lo, "second")} apart` : `Payments arrived about every ${mean.toLocaleString("en-US")} seconds`;
      const between = `between ${count(num(v.gaps) + 1, "payment")}`;
      return { title, sentence: lo === hi ? `Every gap ${between} was the same length.` : `The gaps ${between} ran from ${count(lo, "second")} to ${count(hi, "second")}.` };
    }
    case "self_payment_share": {
      const k = num(v.self_payments);
      return { title: k ? `${count(k, "payment")} came from the target itself` : "No payment came from the target itself", sentence: `${k} of ${count(num(v.payment_count), "payment")} (${v.share_percent}).` };
    }
    case "busiest_day_share":
      return { title: present ? `${v.payments_that_day} of the payments fell on one day` : "Payments are not bunched on one day", sentence: `The busiest day, ${v.busiest_day}, had ${v.share_percent} of the payments.` };
    case "time_of_day": {
      const hour = `${String(v.busiest_hour_utc).padStart(2, "0")}:00 UTC`;
      const all = num(v.payments_in_busiest_hour) === num(v.payments);
      return { title: present ? (all ? `All ${v.payments} payments fell in the ${hour} hour` : `${v.share_percent} of payments fell in the ${hour} hour`) : "Payments are spread across the day", sentence: num(v.hours_with_payments) === 1 ? "No other hour of the day had any." : `Payments fell in ${count(num(v.hours_with_payments), "different hour")} of the day.` };
    }
    case "amount_roundness":
      return { title: present ? "Most amounts are round numbers" : "Most amounts are not round numbers", sentence: `${v.round_payments} of ${count(num(v.payments), "payment")} (${v.share_percent}) were whole units.` };
    case "amount_repeat":
      return { title: present ? "One exact amount was paid again and again" : "No amount dominates", sentence: `${v.payments_with_that_amount} of ${count(num(v.payments), "payment")} were exactly ${xlm(num(v.most_common_amount_stroops ?? 0))}.` };
    case "payments_per_transaction":
      return { title: present ? "Most payments were grouped into shared transactions" : "Payments were sent one per transaction", sentence: `${count(num(v.payments), "payment")} in ${count(num(v.transactions), "transaction")}.` };
    case "same_ledger":
      return { title: present ? "Payments landed in the same ledger" : "Payments landed in different ledgers", sentence: `At most ${count(num(v.payments_in_busiest_ledger), "payment")} closed together, at ${stamp(String(v.busiest_close_time))}.` };
    case "return_loops": {
      const back = num(v.returned_to_payers_stroops);
      return { title: present ? "Money went back to the paying addresses" : "No money went back to the payers", sentence: present ? `${addresses(num(v.payers_with_return))} got back ${xlm(back)} in this period.` : "Checked over classic payments the target sent in this period." };
    }
    case "payer_turnover":
      return { title: present ? "Most payers paid only once" : "Many payers paid more than once", sentence: `${v.paid_once} of ${addresses(num(v.payers))} paid once in this period.` };
    case "single_fee_payer":
      return { title: "One account paid every network fee", sentence: `It covered ${count(num(v.transactions), "transaction")} from ${addresses(num(v.payer_addresses))}. Paying fees for others is a normal Stellar feature.` };
    case "fee_paid_by_target":
      return { title: present ? "The target paid most network fees itself" : "Other accounts paid most network fees", sentence: `${v.fee_paid_by_target} of ${count(num(v.transactions_looked_up), "transaction")} (${v.share_percent}).` };
    default:
      return fallback(label(s.id));
  }
}

/** The rule that decides whether a check is flagged or present, stated with its threshold. */
function ruleFor(id: string, v: Record<string, unknown>, ft: Record<string, string>, st: Record<string, string>): string | null {
  const at = (x?: string) => (x === undefined ? "?" : percent(x));
  switch (id) {
    case "payer_concentration": {
      const hhi = Number(v.hhi), min = Number(st.hhi_min);
      const top = num(v.top_payer_share_percent), topMin = Number(shift(ft.high_top_payer_share ?? "0.5", 2));
      const also = top < topMin ? ` The separate largest-payer rule (${topMin}%) was not met.` : "";
      return `Rule: concentration index ${min.toLocaleString("en-US")} or more out of 10,000. Here it is ${hhi.toLocaleString("en-US")}.${also}`;
    }
    case "top_payer_share": return `Rule: the largest payer sent ${at(ft.high_top_payer_share)} or more of the volume.`;
    case "self_payment_share": return `Rule: ${at(ft.high_self_payment_share)} or more of payments came from the target.`;
    case "busiest_day_share": return `Rule: one day holds ${at(ft.high_busiest_day_share)} or more of the payments.`;
    case "shared_funder": return "Rule: two or more payers have the same creator.";
    case "payer_clusters": return `Rule: at least ${st.min_cluster_size} payers have the same creator.`;
    case "single_fee_payer": return "Rule: one account paid the fees of payments from two or more addresses.";
    case "time_of_day": return `Rule: one UTC hour holds ${at(st.busiest_hour_share)} or more of the payments.`;
    case "amount_roundness": return `Rule: ${at(st.round_amount_share)} or more of amounts are whole units.`;
    case "amount_repeat": return `Rule: one exact amount in ${at(st.repeat_amount_share)} or more of payments, at least ${st.repeat_amount_min_count} times.`;
    case "payments_per_transaction": return `Rule: ${at(st.shared_transaction_share)} or more of payments share a transaction.`;
    case "same_ledger": return `Rule: one ledger holds ${at(st.same_close_time_share)} or more of the payments.`;
    case "payment_regularity": return `Rule: the gaps vary by no more than ${at(st.gap_cv_max)} of their average.`;
    case "return_loops": return "Rule: any observed payment back to a payer.";
    case "payer_turnover": return `Rule: ${at(st.payers_paid_once_share)} or more of at least ${st.min_payers_for_turnover} payers paid once.`;
    case "fee_paid_by_target": return `Rule: the target paid ${at(st.target_fee_share)} or more of at least ${st.min_transactions_for_fee} fees.`;
    default: return null;
  }
}

const REF_RANK = { direct: 2, all_inputs: 1, none: 0 } as const;
/** Of two source lists for the same check, keep the one that names records; never mix their items. */
const bestRefs = (a: SourceRefs | null, b: SourceRefs | null): SourceRefs | null =>
  !a ? b : !b ? a : REF_RANK[b.basis] > REF_RANK[a.basis] ? b : a;

/** Findings and structural signals as one list without duplicates, in the findings' order (flagged first). */
export function mergeChecks(findings: Findings | null, signals: Signals | null): Item[] {
  const ft = findings?.thresholds ?? {}, st = signals?.thresholds ?? {};
  const overview = findings?.findings.find((f) => f.id === "activity_overview");
  const clusters = signals?.signals.find((s) => s.id === "payer_concentration");
  const payers = num(overview?.values.distinct_payers ?? clusters?.values.payers ?? 0);
  const items = new Map<string, Item & { rank: number }>();

  const add = (src: Finding | Signal, state: ItemState, flagged: boolean, category: string | null) => {
    const key = KEY[src.id] ?? src.id;
    const values = src.values as Record<string, unknown>;
    const d = state === "no_data"
      ? { title: "title" in src ? src.title : label(src.id), sentence: plain(src.text) }
      : describe(src, state === "present", payers);
    // Higher rank wins the title: flagged over present, and the finding over its duplicate signal.
    const rank = (flagged ? 4 : 0) + (state === "present" ? 2 : state === "not_seen" ? 1 : 0);
    const prev = items.get(key);
    const next = {
      key, state, flagged, ...d, rule: state === "no_data" ? null : ruleFor(src.id, values, ft, st), category, glossary: src.glossary,
      raw: [src.text], evidence: src.evidence, refs: src.refs ?? null, rank,
    };
    if (!prev) { items.set(key, next); return; }
    const best = rank > prev.rank ? next : prev;
    items.set(key, {
      ...best, flagged: prev.flagged || flagged, category: prev.category ?? category,
      raw: [...prev.raw, src.text], evidence: [...new Set([...prev.evidence, ...src.evidence])],
      refs: bestRefs(prev.refs, src.refs ?? null),
    });
  };

  for (const f of findings?.findings ?? []) {
    if (f.id === "activity_overview") continue;
    add(f, f.flagged ? "present" : "not_seen", f.flagged, f.category);
  }
  for (const s of signals?.signals ?? []) {
    add(s, s.status !== "ok" ? "no_data" : s.pattern_present ? "present" : "not_seen", false, null);
  }
  return [...items.values()].map(({ rank: _, ...item }) => item);
}

/** Display names of the stored levels. The API keeps High / Medium / Low; older stored evidence has no `support` field. */
export const SUPPORT = { High: "Strong", Medium: "Moderate", Low: "Limited" } as const;
export const supportOf = (c: { label: "High" | "Medium" | "Low"; support?: string }): string => c.support ?? SUPPORT[c.label];

/** One line saying why the estimate support is what it is. */
export function confidenceReason(c: Confidence, assumedCount: number): string {
  const short: Record<string, string> = {
    no_scenario: "there is no estimate", estimate_missing: "there is no estimate", scenario_not_complete: "the plan result is incomplete",
    conversion_by_hand: "the conversion rate was typed in by hand", many_assumed_parameters: `${count(assumedCount, "cost item")} are not included`,
    assumed_parameters: `${count(assumedCount, "cost item")} ${assumedCount === 1 ? "is" : "are"} not included`,
    feasibility_not_validated: "the plan's own feasibility checklist has open items", data_failed: "data collection failed",
    data_partial: "not all of the data was collected", no_data_quality: "there is no data-quality record",
  };
  if (!c.reasons.length) return "Nothing lowered it.";
  const text = c.reasons.map((r) => short[r.code] ?? plain(r.text)).join(", and ");
  return text[0].toUpperCase() + text.slice(1) + ".";
}

/** Readable UTC date for the header, e.g. "27 Dec 2026, 00:00". */
export function longDate(iso: string): string {
  const d = new Date(iso);
  const month = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][d.getUTCMonth()];
  return `${d.getUTCDate()} ${month} ${d.getUTCFullYear()}, ${iso.slice(11, 16)}`;
}

export type Tab = "overview" | "payments" | "cost" | "evidence";
export const TABS: { id: Tab; label: string }[] = [
  { id: "overview", label: "Overview" }, { id: "payments", label: "Payments" }, { id: "cost", label: "Cost" }, { id: "evidence", label: "Evidence" },
];
/** Old section names (and the new ones) → the tab that holds them now. */
export const SECTIONS: Record<string, Tab> = {
  decision: "overview", next: "overview", questions: "overview", covers: "overview",
  findings: "payments", signals: "payments", flow: "payments", timeline: "payments",
  cost: "cost", "what-if": "cost", plans: "cost", player: "cost", profiles: "cost", range: "cost", sources: "cost",
  "data-quality": "evidence", soroban: "evidence", recorded: "evidence", confidence: "evidence", coverage: "evidence", trace: "evidence", validation: "evidence",
};
/** `#/analysis/{id}/{tab or section}` → which tab to show and which section to scroll to. */
export function routePart(part: string | undefined): { tab: Tab; section: string | null } {
  if (!part) return { tab: "overview", section: null };
  if (TABS.some((t) => t.id === part) && part !== "cost") return { tab: part as Tab, section: null };
  const tab = SECTIONS[part];
  return tab ? { tab, section: part === "cost" ? null : part } : { tab: "overview", section: null };
}
