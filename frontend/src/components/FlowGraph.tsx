import { useState } from "react";
import type { Result } from "../api/client";
import { count, plain } from "../copy";
import { short, units } from "../format";

const SHOWN = 10;

export function FlowGraph({ result, target, unit }: { result: Result; target: string; unit: string }) {
  const rel = result.relationships;
  const steps = result.scenario?.plan.steps ?? [];
  const [assumed, setAssumed] = useState(true);
  const [selected, setSelected] = useState<string | null>(null);
  if (!rel) return <p className="note">Relationship data is not available for this analysis.</p>;
  if (!rel.edges.length) return <p className="note">No observed payments in this period, so there is nothing to draw.</p>;

  const edges = rel.edges.slice(0, SHOWN);
  const H = Math.max(260, edges.length * 46 + 40), ty = H / 2;
  const max = Math.max(...edges.map((e) => e.volume_stroops), 1);
  const edge = edges.find((e) => e.source === selected) ?? edges[0];
  const hasReturn = steps.some((s) => s.kind === "return");

  return (
    <>
      <div className="toolbar">
        <span className="key observed">Observed payment</span>
        <span className="key assumed">Assumed scenario step (not observed)</span>
        <label className="check"><input type="checkbox" checked={assumed} onChange={(e) => setAssumed(e.target.checked)} /> Show assumed steps</label>
      </div>
      <p className="hint swipe">Scroll the diagram sideways to see all of it.</p>
      <div className="scroll">
        <svg className="flow" viewBox={`0 0 860 ${H}`} role="group" aria-label="Payments from payer addresses to the target">
          {edges.map((e, i) => {
            const y = 30 + i * ((H - 60) / Math.max(1, edges.length - 1) || 0) + (edges.length === 1 ? ty - 30 : 0);
            const on = e.source === edge.source;
            const d = `M170 ${y} C 400 ${y}, 480 ${ty}, 690 ${ty}`;
            return (
              <g key={e.source} className={`edge ${on ? "on" : ""}`} tabIndex={0} role="button" aria-pressed={on}
                aria-label={`${e.source}: ${count(e.payment_count, "payment")}, ${units(e.volume_stroops)} ${unit}`}
                onClick={() => setSelected(e.source)} onKeyDown={(k) => (k.key === "Enter" || k.key === " ") && (k.preventDefault(), setSelected(e.source))}>
                <path d={d} className="hit" />
                <path d={d} className="trail" style={{ strokeWidth: 3 + (e.volume_stroops / max) * 5 }} />
                {assumed && hasReturn && <path d={`M690 ${ty + 8} C 480 ${ty + 24}, 400 ${y + 14}, 170 ${y + 10}`} className="trail back" />}
                <rect x="10" y={y - 14} width="160" height="28" rx="3" />
                <text x="20" y={y + 4}>{short(e.source)}</text>
                <text x="162" y={y + 4} textAnchor="end" className="count">×{e.payment_count}</text>
              </g>
            );
          })}
          <g className="target">
            <circle cx="722" cy={ty} r="32" className="pulse" />
            <text x="722" y={ty + 54} textAnchor="middle">target {short(target)}</text>
          </g>
        </svg>
      </div>
      {(rel.edges_total > edges.length || rel.edges_truncated) && (
        <p className="note warn">Showing the {edges.length} largest of {rel.edges_total} payer addresses.</p>
      )}
      <div className="detail">
        <h3>Observed: <span className="mono break">{edge.source}</span></h3>
        <p>{count(edge.payment_count, "payment")}, {units(edge.volume_stroops)} {unit}. Source records:</p>
        <div className="chips">
          {edge.source_urls.map((u, i) => <a key={u} className="chip" href={u} target="_blank" rel="noreferrer">operation {i + 1} ↗</a>)}
          {!edge.source_urls.length && <span className="hint">No source link was recorded.</span>}
        </div>
        {edge.refs_truncated && <p className="hint">Only the first {edge.operation_ids.length} references are listed.</p>}
      </div>
      {assumed && steps.length > 0 && <>
        <h3>Assumed plan steps</h3>
        <ol className="steps">
          {steps.map((s) => (
            <li key={s.kind}>
              Assumed: {plain(s.description)}
              <span className="mono"> · {count(s.operation_count, "operation")}{s.amount_stroops !== null && ` · ${units(s.amount_stroops)} ${unit}`}</span>
            </li>
          ))}
        </ol>
      </>}
    </>
  );
}
