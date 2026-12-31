import { useState } from "react";
import type { Result } from "../api/client";
import { count, plain } from "../copy";
import { short, units } from "../format";
import { splitSent } from "../flowLayers";

const SHOWN = 10;

type Out = NonNullable<Result["outgoing"]>["operations"][number];

/** Layers: observed payments in, observed payments the target sent (only what was collected), and assumed plan steps drawn apart. */
export function FlowGraph({ result, target, unit, analysisId }: { result: Result; target: string; unit: string; analysisId?: string }) {
  const rel = result.relationships;
  const steps = result.scenario?.plan.steps ?? [];
  const og = result.outgoing;
  const [layers, setLayers] = useState({ incoming: true, outgoing: true, assumed: true });
  const [selected, setSelected] = useState<string | null>(null);
  const [step, setStep] = useState<string | null>(null);
  if (!rel) return <p className="note">Relationship data is not available for this analysis.</p>;
  if (!rel.edges.length) return <p className="note">No observed payments in this period, so there is nothing to draw.</p>;

  const edges = rel.edges.slice(0, SHOWN);
  const payers = new Set(rel.edges.map((e) => e.source));
  const sent = og?.operations ?? [];
  const drawn = new Set(edges.map((e) => e.source));
  const { back, others, hiddenPayerReturns } = splitSent(sent, drawn, payers);
  const rows = [...edges.map((e) => e.source), ...(others.length ? ["__others"] : [])];
  const H = Math.max(260, rows.length * 46 + 40), ty = H / 2;
  const max = Math.max(...edges.map((e) => e.volume_stroops), 1);
  const sum = (l: Out[]) => l.reduce((a, o) => a + o.amount_stroops, 0);
  const yOf = (i: number) => 30 + i * ((H - 60) / Math.max(1, rows.length - 1) || 0) + (rows.length === 1 ? ty - 30 : 0);
  const sel = rows.includes(selected ?? "") ? selected! : rows[0];
  const edge = edges.find((e) => e.source === sel);
  const sentHere = sel === "__others" ? others : back.get(sel) ?? [];
  const toggle = (k: keyof typeof layers) => setLayers((l) => ({ ...l, [k]: !l[k] }));
  const sentState = !og ? "not collected for this analysis" : og.status === "partial" ? "collected only in part, so some may be missing" : sent.length ? "" : "none were found";

  return (
    <>
      <div className="toolbar">
        <label className="check"><input type="checkbox" checked={layers.incoming} onChange={() => toggle("incoming")} /> <span className="key observed">Observed: payments in</span></label>
        <label className="check"><input type="checkbox" checked={layers.outgoing} onChange={() => toggle("outgoing")} /> <span className="key sent">Observed: payments sent by the target</span></label>
        <label className="check"><input type="checkbox" checked={layers.assumed} onChange={() => toggle("assumed")} /> <span className="key assumed">Assumed plan steps (not observed)</span></label>
      </div>
      <p className="hint swipe">Scroll the diagram sideways to see all of it.</p>
      <div className="scroll">
        <svg className="flow" viewBox={`0 0 860 ${H}`} role="group" aria-label="Payments from payer addresses to the target and payments the target sent">
          <defs>
            <marker id="arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L8 4 L0 8 z" className="arrowhead" /></marker>
          </defs>
          {rows.map((src, i) => {
            const y = yOf(i), on = src === sel, e = edges.find((x) => x.source === src), ret = src === "__others" ? others : back.get(src) ?? [];
            const d = `M170 ${y} C 400 ${y}, 480 ${ty}, 690 ${ty}`;
            const label = src === "__others" ? "other addresses" : short(src);
            return (
              <g key={src} className={`edge ${on ? "on" : ""}`} tabIndex={0} role="button" aria-pressed={on}
                aria-label={`${src === "__others" ? "Other addresses the target paid" : src}${e ? `: ${count(e.payment_count, "payment")} in, ${units(e.volume_stroops)} ${unit}` : ""}${ret.length ? `; ${count(ret.length, "payment")} sent by the target, ${units(sum(ret))} ${unit}` : ""}`}
                onClick={() => setSelected(src)} onKeyDown={(k) => (k.key === "Enter" || k.key === " ") && (k.preventDefault(), setSelected(src))}>
                {e && layers.incoming && <><path d={d} className="hit" /><path d={d} className="trail" style={{ strokeWidth: 3 + (e.volume_stroops / max) * 5 }} /></>}
                {layers.outgoing && ret.length > 0 && <path d={`M690 ${ty + 8} C 480 ${ty + 24}, 400 ${y + 14}, 176 ${y + 10}`} className="trail back" markerEnd="url(#arr)" />}
                <rect x="10" y={y - 14} width="160" height="28" rx="3" />
                <text x="20" y={y + 4}>{label}</text>
                <text x="162" y={y + 4} textAnchor="end" className="count">{e ? `×${e.payment_count}` : ""}{ret.length ? ` ↩${ret.length}` : ""}</text>
              </g>
            );
          })}
          <g className="target">
            <circle cx="722" cy={ty} r="32" className="pulse" />
            <text x="722" y={ty + 54} textAnchor="middle">target {short(target)}</text>
          </g>
        </svg>
      </div>
      <ul className="list flownotes">
        {(rel.edges_total > edges.length || rel.edges_truncated) && <li>Showing the {edges.length} largest of {rel.edges_total} payer addresses; the rest are not drawn.</li>}
        <li>Payments sent by the target: {sentState || `${count(sent.length, "payment")} counted, ${units(sum(sent))} ${unit}`}. ↩ marks payments the target sent to an address that also paid it; "other addresses" adds up the rest.</li>
        {hiddenPayerReturns > 0 && <li>{count(hiddenPayerReturns, "payment")} sent to payer addresses that are not drawn.</li>}
        <li>Only classic payments are drawn. Path payments, account merges, claimable balances and contract transfers are not, and an arrow does not say why money moved.</li>
      </ul>
      <div className="detail">
        <h3>{sel === "__others" ? "Observed: other addresses the target paid" : <>Observed: <span className="mono break">{sel}</span></>}</h3>
        {edge && <>
          <p>In: {count(edge.payment_count, "payment")}, {units(edge.volume_stroops)} {unit}. Source records:</p>
          <div className="chips">
            {edge.source_urls.map((u, i) => <a key={u} className="chip" href={u} target="_blank" rel="noreferrer">operation {i + 1} ↗</a>)}
            {!edge.source_urls.length && <span className="hint">No source link was recorded.</span>}
          </div>
          {edge.refs_truncated && <p className="hint">Only the first {edge.operation_ids.length} references are listed.</p>}
        </>}
        {sentHere.length > 0 && <>
          <p>Sent by the target: {count(sentHere.length, "payment")}, {units(sum(sentHere))} {unit}{sel === "__others" ? ` to ${count(new Set(sentHere.map((o) => o.recipient)).size, "address", "addresses")}` : ""}. Source records:</p>
          <div className="chips">
            {sentHere.slice(0, 25).map((o, i) => o.source_url ? <a key={o.operation_id} className="chip" href={o.source_url} target="_blank" rel="noreferrer">operation {i + 1} ↗</a> : <span key={o.operation_id} className="hint">operation {i + 1} (no link)</span>)}
          </div>
          {sentHere.length > 25 && <p className="hint">The first 25 of {sentHere.length} are linked.</p>}
        </>}
        {edge && !sentHere.length && <p className="hint">The target sent no counted payment to this address in the period{og?.status === "partial" || !og ? ", but that is unknown: " + sentState : ""}.</p>}
      </div>
      {layers.assumed && steps.length > 0 && <>
        <h3>Assumed plan steps</h3>
        <p className="hint">These come from the cost model, not from the chain. They are not drawn between addresses because the data does not say which addresses a plan would use.</p>
        <ol className="steps">
          {steps.map((s) => (
            <li key={s.kind}>
              <button type="button" className={`link ${step === s.kind ? "on" : ""}`} aria-pressed={step === s.kind} onClick={() => setStep(step === s.kind ? null : s.kind)}>
                Assumed: {plain(s.description)}
              </button>
              <span className="mono"> · {count(s.operation_count, "operation")}{s.amount_stroops !== null && ` · ${units(s.amount_stroops)} ${unit}`}</span>
              {step === s.kind && <span className="hint"> Not observed. {s.kind === "return" ? "The model assumes this step; observed payments sent by the target are the layer above. " : ""}{analysisId && <a href={`#/analysis/${analysisId}/player`}>Open in the step player</a>}</span>}
            </li>
          ))}
        </ol>
      </>}
    </>
  );
}
