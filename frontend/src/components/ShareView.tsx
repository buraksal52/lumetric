import { useEffect, useState } from "react";
import { api } from "../api/client";
import { label as words, plain, supportOf } from "../copy";
import { assetLabel, stamp, units } from "../format";
import { AddressMark } from "./AddressMark";

/* eslint-disable @typescript-eslint/no-explicit-any */
/** REPORT-07: read-only, print-friendly view built from the evidence file only (so what is shown is what the hash covers). */
export function ShareView({ id }: { id: string }) {
  const [ev, setEv] = useState<any>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.evidence(id).then((e) => setEv(e), (e) => setError(e.message)); }, [id]);
  if (error) return <main className="page share"><p className="note error" role="alert">{error}</p></main>;
  if (!ev) return <main className="page share"><p className="loading">Loading report…</p></main>;
  const inp = ev.input, a = ev.analysis, m = ev.observed?.measurements, sc = ev.scenario, dec = ev.decision_card, conf = ev.confidence, kf = ev.key_findings;
  const unit = assetLabel(inp.asset.type === "native" ? "native" : inp.asset.code);
  const comps: any[] = sc?.intermediate_calculations ?? [];
  return (
    <main className="page share">
      <div className="share-actions"><a className="btn secondary" href={`#/analysis/${id}`}>Back to the interactive report</a> <button className="btn primary" onClick={() => window.print()}>Print or save as PDF</button></div>
      <h1>Lumetric report</h1>
      <p className="addr-cell"><AddressMark address={inp.target} /><span className="mono break">{inp.target}</span></p>
      <p>{inp.network} · {unit} · {stamp(inp.start)} → {stamp(inp.end)} · status <strong>{a.status}</strong></p>
      {inp.label && <p className="note"><strong>Label:</strong> {inp.label}</p>}
      {inp.network === "public" && <p className="note">Public network (Mainnet), read-only analysis.</p>}
      {a.status !== "complete" && <p className="note warn">This analysis is {a.status}. {plain(a.error ?? "")} {plain(ev.incomplete_reasons?.join("; ") ?? "")}</p>}

      {m && <section><h2>Observed</h2><ul className="list">
        <li>Payments counted: {m.payment_count} from {m.distinct_payers} payer addresses (addresses, not people)</li>
        <li>Volume: {units(m.volume_stroops)} {unit}; payments from the target itself: {m.self_payments}</li>
        <li>Coverage: {ev.source.coverage}; pages: {ev.source.pages_fetched}, records: {ev.source.records_seen}, read from {ev.source.base_url}{ev.source.partial_reasons?.length ? ` (${ev.source.partial_reasons.join("; ")})` : ""}</li></ul></section>}

      {sc && <section><h2>Scenario estimate</h2>
        <p><strong>{sc.result.estimated_total_stroops === null ? "No estimate" : `${units(sc.result.estimated_total_stroops)} ${sc.result.unit}`}</strong> ({words(sc.name)} {sc.version}, {words(sc.status)}). {plain(sc.result.statement)}</p>
        {comps.length > 0 && <table className="table"><thead><tr><th>Component</th><th>Amount</th><th>Basis</th></tr></thead><tbody>
          {comps.map((c) => <tr key={c.name}><td>{words(c.name)}</td><td>{c.amount_stroops === null ? "not provided" : `${units(c.amount_stroops)} ${c.unit}`}</td><td>{c.basis}</td></tr>)}</tbody></table>}
        {sc.assumptions?.length > 0 && <><h3>Assumptions</h3><ul className="list">{sc.assumptions.map((x: any, i: number) => <li key={i}>{typeof x === "string" ? x : `${words(x.name ?? "")} (${x.basis}): ${plain(x.statement)}`}</li>)}</ul></>}
        {sc.result.missing_inputs?.length > 0 && <p className="note warn">Missing inputs: {sc.result.missing_inputs.map(words).join(", ")}.</p>}</section>}

      {dec && <section><h2>Reward against the estimate</h2><p><strong>{words(dec.band)}</strong>: {plain(dec.summary)}</p>
        <ul className="list">{dec.reasons?.map((r: string) => <li key={r}>{plain(r)}</li>)}{dec.limits?.map((r: string) => <li key={r}>{plain(r)}</li>)}</ul></section>}

      {kf?.findings?.length > 0 && <section><h2>Key findings</h2><ul className="list">{kf.findings.map((f: any) => <li key={f.id}>{f.flagged ? "Worth a look: " : ""}{plain(f.text)}</li>)}</ul></section>}
      {conf && <section><h2>Estimate support: {supportOf(conf)}</h2><p>{conf.statement}</p><ul className="list">{conf.reasons?.map((r: any) => <li key={r.code}>{plain(r.text)}</li>)}</ul></section>}

      <section><h2>Limitations</h2><ul className="list">{ev.limitations.map((l: string) => <li key={l}>{plain(l)}</li>)}{ev.warnings?.map((l: string) => <li key={l}>{plain(l)}</li>)}</ul>
        <p>This is decision support. An estimate is not a proven minimum cost, and nothing here is a fraud verdict.</p></section>

      <section><h2>Evidence hash</h2>
        <p className="mono break">{ev.integrity.algorithm}: {ev.integrity.hash}</p>
        <p>The hash is computed over the evidence JSON of this analysis (version {ev.evidence_version}). It detects changes to that file only; it does not prove the data is correct or complete. Download the evidence JSON from the interactive report to check it.</p>
        <p className="hint">Access: this page applies no extra permission. Whoever can reach the dashboard (and its API, when a shared token is configured) and knows the analysis id can open it. No public link is created.</p></section>
    </main>
  );
}
