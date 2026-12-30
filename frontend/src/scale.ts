// Geometry for the drawings. Pure functions; every circle's AREA is proportional to its amount.

export type Point = { x: number; y: number; r: number };

/** Radius in data units: area (π·r²) is proportional to the value, with no minimum size. */
export const radius = (value: number) => Math.sqrt(Math.max(value, 0));

/** Keep the largest `max - 1` items and sum the rest into one group, when there are more than `max`. */
export function groupSmallest<T>(items: T[], value: (t: T) => number, max = 60): { kept: T[]; rest: { count: number; total: number } | null } {
  if (items.length <= max) return { kept: items, rest: null };
  const sorted = [...items].sort((a, b) => value(b) - value(a));
  const small = sorted.slice(max - 1);
  return { kept: sorted.slice(0, max - 1), rest: { count: small.length, total: small.reduce((s, t) => s + value(t), 0) } };
}

/** Deterministic circle packing: largest first, each as close to the centre as it fits without overlapping. Keeps input order. */
export function pack(radii: number[]): Point[] {
  const order = radii.map((r, i) => ({ r, i })).sort((a, b) => b.r - a.r || a.i - b.i);
  const mean = radii.reduce((s, r) => s + r, 0) / Math.max(radii.length, 1);
  const gap = mean * 0.12;
  const placed: (Point & { i: number })[] = [];
  for (const { r, i } of order) {
    let best: { x: number; y: number; d: number } | null = null;
    for (const p of placed) {
      const dist = p.r + r + gap;
      for (let a = 0; a < 36; a++) {
        const x = p.x + dist * Math.cos((a * Math.PI) / 18), y = p.y + dist * Math.sin((a * Math.PI) / 18);
        const d = x * x + y * y * 1.3;
        if (best && d >= best.d) continue;
        if (placed.every((q) => Math.hypot(q.x - x, q.y - y) >= q.r + r + gap * 0.999)) best = { x, y, d };
      }
    }
    placed.push({ x: best?.x ?? 0, y: best?.y ?? 0, r, i });
  }
  return placed.sort((a, b) => a.i - b.i).map(({ x, y, r }) => ({ x, y, r }));
}

export type Layout = { k: number; dots: Point[]; cluster: { x: number; width: number }; cost: Point | null; reward: Point | null };

/**
 * Cluster, cost circle and reward circle side by side on ONE scale `k` (pixels per √unit). Each column is at least
 * `label` wide so its text fits; `k` is the largest that fits the box.
 */
export function layout(packed: Point[], cost: number | null, reward: number | null, width: number, height: number): Layout {
  const minX = Math.min(...packed.map((p) => p.x - p.r)), maxX = Math.max(...packed.map((p) => p.x + p.r));
  const minY = Math.min(...packed.map((p) => p.y - p.r)), maxY = Math.max(...packed.map((p) => p.y + p.r));
  const singles = [cost, reward].filter((v): v is number => v !== null).map(radius);
  const columns = 1 + singles.length, gap = 8, label = (width - gap * (columns - 1)) / columns * (columns === 1 ? 0 : 0.9);
  const sizes = [maxX - minX, ...singles.map((r) => 2 * r)];
  const tallest = Math.max(maxY - minY, ...singles.map((r) => 2 * r));
  const fits = (k: number) => k * tallest <= height && sizes.reduce((s, w) => s + Math.max(w * k, label), gap * (columns - 1)) <= width;
  let lo = 0, hi = tallest > 0 ? height / tallest : 1;
  if (fits(hi)) lo = hi;
  else for (let n = 0; n < 50; n++) { const mid = (lo + hi) / 2; if (fits(mid)) lo = mid; else hi = mid; }
  const k = lo;
  const widths = sizes.map((w) => Math.max(w * k, label));
  let x = (width - widths.reduce((s, w) => s + w, gap * (columns - 1))) / 2;
  const centres = widths.map((w) => { const c = x + w / 2; x += w + gap; return c; });
  const dx = centres[0] - ((minX + maxX) / 2) * k, dy = height / 2 - ((minY + maxY) / 2) * k;
  let next = 1;
  const single = (v: number | null): Point | null => (v === null ? null : { x: centres[next++], y: height / 2, r: radius(v) * k });
  return {
    k, dots: packed.map((p) => ({ x: p.x * k + dx, y: p.y * k + dy, r: p.r * k })),
    cluster: { x: centres[0], width: widths[0] }, cost: single(cost), reward: single(reward),
  };
}

/** 25 bits from an address (FNV-1a): the same address always gives the same mark. A recognition aid, never a check. */
export function markBits(address: string): boolean[] {
  let h = 0x811c9dc5;
  for (let i = 0; i < address.length; i++) h = Math.imul(h ^ address.charCodeAt(i), 0x01000193) >>> 0;
  return Array.from({ length: 25 }, (_, i) => ((h >>> i) & 1) === 1);
}
