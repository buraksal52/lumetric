// Money is integer stroops (1 unit = 10^7 stroops). Formatting and ratios use BigInt, not floats.
const STROOPS = 10_000_000n;

export function units(stroops: number | null | undefined, trim = true): string {
  if (stroops === null || stroops === undefined) return "unknown";
  const v = BigInt(Math.trunc(stroops));
  const abs = v < 0n ? -v : v;
  const whole = (abs / STROOPS).toLocaleString("en-US");
  let frac = (abs % STROOPS).toString().padStart(7, "0");
  if (trim) frac = frac.replace(/0+$/, "");
  return `${v < 0n ? "−" : ""}${whole}${frac ? "." + frac : ""}`;
}

/** Parse a plain non-negative decimal with at most 7 places into stroops; null if it is anything else. */
export function toStroops(text: string): bigint | null {
  const m = /^(\d+)(?:\.(\d{0,7}))?$/.exec(text.trim());
  return m ? BigInt(m[1]) * STROOPS + BigInt((m[2] ?? "").padEnd(7, "0")) : null;
}

export type GrantResult = { ok: true; percent: string; rewardXlmStroops: bigint } | { ok: false; reason: string };

/**
 * scenario estimate / reward, both in XLM. A reward in another unit needs an explicit, user-entered
 * conversion rate (XLM per 1 reward unit).
 */
export function grantRatio(estimate: number | null, reward: string, unit: string, rate: string): GrantResult {
  if (estimate === null) return { ok: false, reason: "There is no estimate to compare: scenario inputs or data are missing." };
  const amount = toStroops(reward);
  if (amount === null) return { ok: false, reason: "Enter the reward as a number with at most 7 decimals." };
  if (amount === 0n) return { ok: false, reason: "The reward must be greater than zero." };
  let xlm = amount;
  if (unit.trim().toUpperCase() !== "XLM") {
    if (!unit.trim()) return { ok: false, reason: "Enter the reward unit." };
    const r = toStroops(rate);
    if (r === null || r === 0n) return { ok: false, reason: `Enter how many XLM equal 1 ${unit.trim()}. Units are never mixed without a rate.` };
    xlm = (amount * r) / STROOPS;
    if (xlm === 0n) return { ok: false, reason: "The converted reward rounds to zero." };
  }
  const bp = (BigInt(estimate) * 1_000_000n) / xlm; // ten-thousandths of a percent
  const percent = bp === 0n && estimate > 0 ? "< 0.0001%" : `${(bp / 10_000n).toLocaleString("en-US")}.${(bp % 10_000n).toString().padStart(4, "0")}%`;
  return { ok: true, percent, rewardXlmStroops: xlm };
}

export const short = (a: string) => (a.length > 12 ? `${a.slice(0, 4)}…${a.slice(-4)}` : a);
export const day = (iso: string) => iso.slice(0, 10);
export const stamp = (iso: string) => iso.slice(0, 16).replace("T", " ") + " UTC";
export const assetLabel = (key: string) => (key === "native" ? "XLM" : key.split(":")[0]);
export const words = (s: string) => s.replace(/_/g, " ");

/** Shape check only; the API also verifies the checksum. Returns "" when the address looks valid. */
export function addressError(address: string): string {
  const a = address.trim();
  if (!a) return "Enter a Stellar address. It starts with G.";
  return /^G[A-Z2-7]{55}$/.test(a) ? "" : "That is not a Stellar address: it needs 56 characters (A–Z, 2–7) starting with G.";
}
