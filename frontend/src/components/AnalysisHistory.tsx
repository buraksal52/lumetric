import { useEffect, useState } from "react";
import { api, type Comparison, type Summary } from "../api/client";
import { assetLabel, day, short, stamp, units, words } from "../format";
import { AddressMark } from "./AddressMark";

export function AnalysisHistory() {
  const [rows, setRows] = useState<Summary[] | null>(null);
  const [error, setError] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const [cmp, setCmp] = useState<Comparison | null>(null);
  const [filter, setFilter] = useState("");

  useEffect(() => { api.list().then(setRows, (e) => setError(e.message)); }, []);

  const toggle = (id: string) => { setCmp(null); setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p.slice(-1), id])); };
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
          <span className="hint">Tick two rows to compare them.</span>
          <button className="btn primary" disabled={picked.length !== 2} onClick={compare}>Compare ({picked.length}/2)</button>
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
