import { useEffect, useState } from "react";
import { api, type SideBySide, type SideSummary } from "../api/client";
import { assetLabel, short, stamp, units } from "../format";
import { AddressMark } from "./AddressMark";

const fmt = (key: string, v: number | null, asset: string) =>
  v === null ? "unknown" : key === "volume_stroops" ? `${units(v)} ${assetLabel(asset)}` : key === "estimated_total_stroops" ? `${units(v)} XLM` : v.toLocaleString("en-US");
const SEV: Record<string, string> = { blocking: "Blocks the comparison", blocking_estimates: "Blocks the estimate comparison", warning: "Warning" };
const sentence = (d: string | null, l: string, r: string) => (d === "equal" ? "Equal" : d === "left_higher" ? `${l} is higher` : d === "right_higher" ? `${r} is higher` : "No direction stated");

function Head({ s, side }: { s: SideSummary; side: string }) {
  return (
    <th scope="col">
      <span className="addr-cell"><AddressMark address={s.target} size={20} /><a className="mono" href={`#/analysis/${s.id}`} title={s.target}>{short(s.target)}</a></span>
      <span className="hint stack">{side} · {s.network === "public" ? "Mainnet" : "Testnet"} · {assetLabel(s.asset)}</span>
      <span className="hint stack">{stamp(s.start)} → {stamp(s.end)}</span>
      {s.label && <span className="badge label">{s.label}</span>}
    </th>
  );
}

/** HACK-04: two stored analyses next to each other, under written rules. Nothing here changes either report. */
export function SideBySideView({ left, right }: { left: string; right: string }) {
  const [data, setData] = useState<SideBySide | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.sideBySide(left, right).then(setData, (e) => setError(e.message)); }, [left, right]);
  if (error) return <p className="note error" role="alert">{error}</p>;
  if (!data) return <p className="loading">Loading comparison…</p>;
  const L = data.left, R = data.right;
  const blocked = !data.observations_comparable;
  return (
    <div className="panel sbs">
      <div className="section-head"><h2>Two addresses side by side</h2><p>Same questions, same period length, same units. Each report stays as it is; open either one from its heading.</p></div>
      {blocked
        ? <p className="note warn" role="status">These two analyses cannot be compared like for like. Their values are listed, but no difference or ordering is stated.</p>
        : !data.estimates_comparable
          ? <p className="note warn" role="status">The observed values can be compared. The plan estimates cannot, because their setup differs.</p>
          : data.issues.length ? <p className="note" role="status">These two can be compared. Read the warnings below first.</p> : <p className="note" role="status">These two can be compared like for like.</p>}
      {data.issues.length > 0 && (
        <ul className="list sbs-issues">{data.issues.map((i, k) => <li key={k}><b>{SEV[i.severity]}.</b> {i.message}</li>)}</ul>
      )}
      <div className="scroll">
        <table className="sbs-table">
          <thead><tr><th scope="col">Metric</th><Head s={L} side="Left" /><Head s={R} side="Right" /><th scope="col">Difference</th></tr></thead>
          <tbody>
            {data.metrics.map((m) => (
              <tr key={m.key}>
                <th scope="row">{m.title}<span className="hint stack">{m.kind}</span></th>
                <td className="r">{fmt(m.key, m.left, L.asset)}</td>
                <td className="r">{fmt(m.key, m.right, R.asset)}</td>
                <td>{m.comparable ? <>{m.delta !== null && m.delta !== 0 ? `${m.delta > 0 ? "+" : "−"}${fmt(m.key, Math.abs(m.delta), L.asset)} (right minus left)` : "0"}<span className="hint stack">{sentence(m.direction, "Left", "Right")}</span></> : <span className="hint">Not compared. {m.why_not}</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {data.parameter_differences.length > 0 && (
        <details className="fold2"><summary>Parameters that differ ({data.parameter_differences.length})</summary>
          <ul className="list">{data.parameter_differences.map((p) => <li key={p.name}><span className="mono">{p.name}</span>: {p.left ?? "not set"} vs {p.right ?? "not set"}</li>)}</ul>
        </details>
      )}
      <details className="fold2"><summary>The comparison rules</summary>
        <ul className="list">{data.rules.map((r) => <li key={r.code}><b>{SEV[r.effect === "blocking_estimates" ? "blocking_estimates" : r.effect]}.</b> {r.text}</li>)}</ul>
      </details>
      <ul className="hint">{data.limits.map((l) => <li key={l}>{l}</li>)}</ul>
      <p><a href="#/history">Back to history</a></p>
    </div>
  );
}
