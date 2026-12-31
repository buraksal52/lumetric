import { useEffect, useState } from "react";
import { api, type Batch, type Comparison, type Summary } from "../api/client";
import { assetLabel, day, short, stamp, units, words } from "../format";
import { AddressMark } from "./AddressMark";

export function AnalysisHistory() {
  const [rows, setRows] = useState<Summary[] | null>(null);
  const [error, setError] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const [cmp, setCmp] = useState<Comparison | null>(null);
  const [batch, setBatch] = useState<Batch | null>(null);
  const [filter, setFilter] = useState("");

  useEffect(() => { api.list().then(setRows, (e) => setError(e.message)); }, []);

  const toggle = (id: string) => { setCmp(null); setBatch(null); setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : p.length >= 20 ? p : [...p, id])); };
  const rank = () => { setError(""); setCmp(null); api.batch(picked).then(setBatch, (e) => setError(e.message)); };
  const compare = () => {
    setError("");
    // older period on the left
    const [a, b] = picked.map((id) => rows!.find((r) => r.id === id)!).sort((x, y) => x.start.localeCompare(y.start));
    api.compare(a.id, b.id).then(setCmp, (e) => setError(e.message));
  };
  const shown = rows?.filter((r) => r.target.toLowerCase().includes(filter.trim().toLowerCase()));
  const value = (k: string, v: number | null) =>
    v === null ? "unknown" : k.includes("stroops") ? units(v) : v.toLocaleString("en-US");

  return (
    <div className="panel">
      {error && <p className="note error" role="alert">{error}</p>}
      {!rows && !error && <p className="loading">Loading history…</p>}
      {rows?.length === 0 && <p>No analyses yet. <a href="#/">Run the first one.</a></p>}
      {!!rows?.length && <>
        <div className="toolbar">
          <input aria-label="Filter by address" placeholder="Filter by address…" value={filter} onChange={(e) => setFilter(e.target.value)} />
          <span className="hint">Tick two rows to compare one address over two periods, or to place two addresses side by side, or two or more to rank them by reward against estimate.</span>
          <button className="btn primary" disabled={picked.length !== 2} onClick={compare}>Compare ({picked.length}/2)</button>
          <a className={`btn ${picked.length === 2 ? "" : "disabled"}`} aria-disabled={picked.length !== 2} href={picked.length === 2 ? `#/side-by-side/${picked[0]}/${picked[1]}` : undefined}>Side by side</a>
          <button className="btn" disabled={picked.length < 2} onClick={rank}>Rank selected ({picked.length})</button>
        </div>
        <div className="scroll">
          <table>
            <thead><tr><th></th><th>Address</th><th>Period</th><th>Asset</th><th>Status</th><th className="r">Estimate (XLM)</th><th>Created</th></tr></thead>
            <tbody>
              {shown!.map((r) => (
                <tr key={r.id} className={picked.includes(r.id) ? "picked" : ""}>
                  <td><input type="checkbox" checked={picked.includes(r.id)} onChange={() => toggle(r.id)} aria-label={`Select analysis of ${r.target}`} /></td>
                  <td><span className="addr-cell"><AddressMark address={r.target} size={20} /><a href={`#/analysis/${r.id}`} className="mono" title={r.target}>{short(r.target)}</a></span></td>
                  <td>{day(r.start)} → {day(r.end)}</td>
                  <td>{assetLabel(r.asset)}</td>
                  <td><span className={`badge ${r.status}`}>{r.status}</span></td>
                  <td className="r">{units(r.estimated_total_stroops)}</td>
                  <td>{stamp(r.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </>}
      {batch && (
        <div className="compare">
          <h3>Ranking by reward against estimate</h3>
          <p className="note">{batch.ranked_by}. {batch.note}</p>
          {batch.groups.map((g, i) => (
            <div key={i} className="scroll">
              <p className="hint">Group {i + 1}: {String(g.basis.network)}, {String(g.basis.asset)}, period {String(g.basis.period_length)}, {String(g.basis.scenario)}</p>
              <table>
                <thead><tr><th>Rank</th><th>Address</th><th>Period</th><th className="r">Estimate (XLM)</th><th className="r">Stated reward (XLM)</th><th className="r">Reward / estimate</th></tr></thead>
                <tbody>{g.ranking.map((e) => (
                  <tr key={e.analysis_id}><td>{e.rank}</td><td><a href={`#/analysis/${e.analysis_id}`} className="mono" title={e.target}>{short(e.target)}</a></td>
                    <td>{day(e.start)} → {day(e.end)}</td><td className="r mono">{units(e.estimate_stroops)}</td><td className="r mono">{units(e.reward_xlm_stroops)}</td><td className="r mono">{e.reward_to_estimate}</td></tr>
                ))}</tbody>
              </table>
            </div>
          ))}
          {batch.groups.length === 0 && <p className="note warn">Nothing could be ranked.</p>}
          {batch.not_ranked.length > 0 && <>
            <h4>Not ranked</h4>
            <ul>{batch.not_ranked.map((n) => <li key={n.analysis_id}><span className="mono" title={n.target}>{short(n.target)}</span>: {n.reason}</li>)}</ul>
          </>}
          <ul className="hint">{batch.limits.map((l) => <li key={l}>{l}</li>)}</ul>
        </div>
      )}
      {cmp && (
        <div className="compare">
          <h3>Comparison</h3>
          <p>
            <span className={`badge ${cmp.observations_comparable ? "complete" : "partial"}`}>observations {cmp.observations_comparable ? "comparable" : "not comparable"}</span>{" "}
            <span className={`badge ${cmp.estimates_comparable ? "complete" : "partial"}`}>estimates {cmp.estimates_comparable ? "comparable" : "not comparable"}</span>
          </p>
          {cmp.issues.map((i, n) => <p key={n} className={`note ${i.severity === "blocking" ? "error" : "warn"}`}>{i.message}</p>)}
          <table>
            <thead><tr><th>Metric</th><th className="r">{day(cmp.left.start)} → {day(cmp.left.end)}</th><th className="r">{day(cmp.right.start)} → {day(cmp.right.end)}</th><th className="r">Difference</th></tr></thead>
            <tbody>{Object.entries(cmp.metrics).map(([k, m]) => (
              <tr key={k}><td>{words(k.replace("_stroops", ""))}</td><td className="r">{value(k, m.left)}</td><td className="r">{value(k, m.right)}</td><td className="r">{m.delta === null ? "n/a" : value(k, m.delta)}</td></tr>
            ))}</tbody>
          </table>
          {cmp.parameter_differences.length > 0 && <>
            <h4>Parameter differences</h4>
            <ul>{cmp.parameter_differences.map((p) => <li key={p.name}><span className="mono">{p.name}</span>: {p.left ?? "not set"} → {p.right ?? "not set"}</li>)}</ul>
          </>}
          <p className="hint">{cmp.note}</p>
        </div>
      )}
    </div>
  );
}
