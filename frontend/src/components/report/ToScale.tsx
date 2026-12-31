import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import type { Analysis, Operation } from "../../api/client";
import { count, roundXlm, xlm } from "../../copy";
import { assetLabel, short, stamp, units } from "../../format";
import { groupSmallest, layout, pack, radius } from "../../scale";

const W = 360, H = 200, HEIGHT = H + 62;

export type Reward = { stroops: number; label: string };

/** True only the first time an analysis is drawn in this browser. */
function useFirstView(id: string) {
  const key = `lumetric.drawn.${id}`;
  const [first] = useState(() => { try { return !localStorage.getItem(key); } catch { return false; } });
  useEffect(() => { try { localStorage.setItem(key, "1"); } catch { /* storage is optional */ } }, [key]);
  return first;
}

export function ToScale({ rec, cost, reward }: { rec: Analysis; cost: number | null; reward: Reward | null }) {
  const req = rec.request;
  const unit = assetLabel(req.asset.type === "native" ? "native" : `${req.asset.code}:${req.asset.issuer}`);
  const ops = rec.result?.observations?.operations ?? [];
  const conversion = rec.result?.scenario?.cost_parameters.conversion as { xlm_per_asset_unit?: string } | null | undefined;
  // XLM per 1 unit of the payment asset. Without it the cost and reward cannot share the payments' scale.
  const rate = req.asset.type === "native" ? 1 : conversion?.xlm_per_asset_unit ? Number(conversion.xlm_per_asset_unit) : null;
  const first = useFirstView(rec.id);
  const [active, setActive] = useState(0);
  const [shown, setShown] = useState<number | null>(null);
  const svg = useRef<SVGSVGElement>(null);

  const { kept, rest, packed, order } = useMemo(() => {
    const g = groupSmallest<Operation>(ops, (o) => o.amount_stroops);
    const byTime = [...g.kept].sort((a, b) => a.created_at.localeCompare(b.created_at));
    const scale = rate ?? 1;
    const values = [...byTime.map((o) => o.amount_stroops * scale), ...(g.rest ? [g.rest.total * scale] : [])];
    return { kept: byTime, rest: g.rest, packed: pack(values.map(radius)), order: values.length };
  }, [ops, rate]);

  if (!ops.length) return <div className="toscale empty"><p>No payments to draw.</p></div>;

  const at = layout(packed, rate === null ? null : cost, rate === null ? null : reward?.stroops ?? null, W, H);
  const volume = rec.result!.observations!.activity.volume_stroops;
  const volumeText = `${unit === "XLM" ? roundXlm(volume) : `${units(volume)} ${unit}`} moved`;
  const describe = (i: number) => {
    if (i >= kept.length) return `${count(rest!.count, "smaller payment")} together: ${units(rest!.total)} ${unit}`;
    const o = kept[i];
    return `${units(o.amount_stroops)} ${unit} · ${stamp(o.created_at).replace(" UTC", "")}:${o.created_at.slice(17, 19)} UTC · from ${short(o.payer)}`;
  };

  function keys(e: KeyboardEvent) {
    const step = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
    if (e.key === "Escape") return setShown(null);
    if (!step) return;
    e.preventDefault();
    const next = (active + step + order) % order;
    setActive(next);
    (svg.current?.querySelectorAll<SVGCircleElement>(".pay")[next])?.focus();
  }
  // Small circles are hard to hit: take the nearest payment within a finger's width.
  function point(e: PointerEvent) {
    const box = svg.current!.getBoundingClientRect();
    const x = ((e.clientX - box.left) * W) / box.width, y = ((e.clientY - box.top) * HEIGHT) / box.height;
    let best = -1, distance = 14;
    at.dots.forEach((d, i) => { const gap = Math.hypot(d.x - x, d.y - y) - d.r; if (gap < distance) { distance = gap; best = i; } });
    setShown(best < 0 ? null : best);
  }

  const single = (p: { x: number; y: number; r: number }, cls: string, value: string, word: string) => (
    <g key={cls}>
      {2 * p.r < 4 && <line className="leader" x1={p.x} x2={p.x} y1={p.y + p.r + 5} y2={H + 2} />}
      <circle className={cls} cx={p.x} cy={p.y} r={p.r} style={{ r: `${p.r}px`, cx: `${p.x}px`, cy: `${p.y}px` }} />
      <g className="label" style={{ transform: `translate(${p.x}px, ${H + 18}px)` }}>
        <text textAnchor="middle">{value}</text><text textAnchor="middle" y="17" className="sub">{word}</text>
      </g>
    </g>
  );
  const summary = `${count(ops.length, "payment")}, ${volumeText}.${cost !== null && rate !== null ? ` Estimated cost under the plan: ${xlm(cost)}.` : ""}${reward && rate !== null ? ` Reward: ${reward.label}.` : ""} Circle areas are drawn to scale.`;

  return (
    <figure className={`toscale ${first ? "enter" : ""}`}>
      <svg ref={svg} viewBox={`0 0 ${W} ${HEIGHT}`} role="group" aria-label={summary}
        onPointerMove={point} onPointerDown={point} onPointerLeave={(e) => e.pointerType === "mouse" && setShown(null)} onKeyDown={keys}>
        {at.dots.map((d, i) => (
          <circle key={kept[i]?.operation_id ?? "rest"} className={`pay ${shown === i ? "on" : ""}`} cx={d.x} cy={d.y} r={d.r}
            style={{ r: `${d.r}px`, cx: `${d.x}px`, cy: `${d.y}px`, animationDelay: `${(i / Math.max(order - 1, 1)) * 1.05}s` }}
            tabIndex={i === Math.min(active, order - 1) ? 0 : -1} role="img" aria-label={describe(i)}
            onFocus={() => { setActive(i); setShown(i); }} onBlur={() => setShown(null)} />
        ))}
        {rest && at.dots[kept.length].r >= 36 && (
          <g className="label" style={{ transform: `translate(${at.dots[kept.length].x}px, ${at.dots[kept.length].y}px)` }} aria-hidden="true">
            <text className="on-group" textAnchor="middle" y="-3">{rest.count} smaller</text><text className="on-group" textAnchor="middle" y="14">payments</text>
          </g>
        )}
        <g className="label" style={{ transform: `translate(${at.cluster.x}px, ${H + 18}px)` }}>
          <text textAnchor="middle">{volumeText.replace(" moved", "")}</text><text textAnchor="middle" y="17" className="sub">moved</text>
        </g>
        {at.cost && single(at.cost, "cost-dot", roundXlm(cost!), "plan estimate")}
        {at.reward && single(at.reward, "reward-ring", reward!.label, "reward")}
      </svg>
      <figcaption>
        <span className="readout2" aria-live="polite">{shown === null ? (rest ? `Areas drawn to scale. ${count(rest.count, "smaller payment")} are one circle.` : "Areas drawn to scale") : describe(shown)}</span>
        {rate === null && <span> The cost is in XLM and there is no conversion rate for {unit}, so it is not drawn.</span>}
      </figcaption>
    </figure>
  );
}
