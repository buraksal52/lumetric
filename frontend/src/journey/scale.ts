// One shared disc scale for the stage. A disc's AREA is proportional to its XLM amount (radius = k·√amount), for
// payments, cost and reward alike. No disc has a minimum size: a tiny cost stays tiny.

export type Mode = "pile" | "time" | "payers";

export type ScaleInput = {
  mode: Mode;
  /** Payment amounts in XLM, in the order they are drawn. */
  values: number[];
  /** Time layout: the merged disc of smaller payments, which has no single time and sits below the row. */
  aside?: number;
  /** Same amounts grouped by column, for the payer layouts. */
  columns?: number[][];
  cost: number | null;
  reward: number | null;
  /** Stage width and floor height in pixels. */
  width: number;
  floor: number;
};

export type Scale = { k: number; lane: number; radius: (amount: number) => number };

const q = Math.sqrt;

export function discScale({ mode, values, aside, columns = [], cost, reward, width, floor }: ScaleInput): Scale {
  const costLane = cost === null ? 0 : Math.min(150, Math.max(112, width * 0.24));
  const w = width - costLane;
  const limits: number[] = [];
  const all = reward ? [...values, reward] : values;
  const largest = Math.max(0, ...all, cost ?? 0);
  if (mode === "pile" && largest > 0) {
    const sum = all.reduce((a, b) => a + b, 0);
    limits.push(floor * (reward ? 0.36 : 0.29) / q(largest), w * (reward ? 0.42 : 0.33) / q(largest));
    if (sum > 0) limits.push(q((w * floor * 0.5) / (Math.PI * sum)));
  } else if (mode === "time" && values.length) {
    const gap = w / values.length, max = Math.max(...values);
    for (let i = 1; i < values.length; i++) limits.push((gap * 0.92) / (q(values[i]) + q(values[i - 1])));
    limits.push((floor * 0.29) / q(max), (w * 0.33) / q(max));
    if (aside) limits.push((floor * 0.16) / q(aside));
  } else if (mode === "payers") {
    for (const column of columns) {
      if (!column.length) continue;
      limits.push((floor * 0.52) / column.reduce((a, v) => a + 2 * q(v), 0), ((w / columns.length) * 0.45) / q(Math.max(...column)));
    }
  }
  if (cost) limits.push((width * 0.19) / q(cost));
  const k = Math.min(...limits.filter((x) => Number.isFinite(x) && x > 0));
  const scale = Number.isFinite(k) ? k : 0;
  return { k: scale, lane: costLane, radius: (amount) => scale * q(Math.max(amount, 0)) };
}
