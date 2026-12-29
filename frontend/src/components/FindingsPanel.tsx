import { useEffect, useState } from "react";
import { api, type Finding, type Findings } from "../api/client";
import { Help } from "./Help";

/** REPORT-05: neutral, rule-based findings from known observations only. Flagged means "look at this", not a conclusion. */
export function FindingsPanel({ id }: { id: string }) {
  const [f, setF] = useState<Findings | null>(null);
  const [error, setError] = useState("");
  const [all, setAll] = useState(false);
  useEffect(() => { api.findings(id).then(setF, (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note error" role="alert">{error}</p>;
  if (!f) return <p className="loading">Loading findings…</p>;
  if (f.findings.length === 0) return <><p className="note">No findings: there are no counted payments to describe.</p>{f.coverage_note && <p className="note warn">{f.coverage_note}</p>}</>;
  const t = f.thresholds;
  const hidden = f.findings.filter((x) => !x.visible_by_default).length;
  const row = (x: Finding) => (
    <li key={x.id} className={x.flagged ? "flagged" : ""}>
      {x.flagged && <span className="tag">worth a look</span>}
      <p>{x.text}<Help k={x.glossary} optional /></p>
      <small className="mono">Based on: {x.evidence.join(", ")}</small>
    </li>
  );
  const pct = (x: string) => parseFloat((Number(x) * 100).toPrecision(6));
  return (
    <>
      {f.coverage_note && <p className="note warn">{f.coverage_note}</p>}
      {f.categories.map((cat) => {
        const rows = f.findings.filter((x) => x.category === cat && (all || x.visible_by_default));
        if (rows.length === 0) return null;
        return (
          <section key={cat} className="finding-group" aria-label={cat}>
            <h3>{cat}</h3>
            <ul className="findings">{rows.map(row)}</ul>
          </section>
        );
      })}
      {hidden > 0 && <button type="button" className="chip" aria-expanded={all} onClick={() => setAll(!all)}>{all ? "Show fewer findings" : `Show all findings (${hidden} more)`}</button>}
      <p className="hint">Flagged at: largest payer ≥ {pct(t.high_top_payer_share)}% of volume, self-payments ≥ {pct(t.high_self_payment_share)}% of payments, busiest day ≥ {pct(t.high_busiest_day_share)}% of payments. {t.note} Findings version {f.version}.</p>
      <ul className="list">{f.limits.map((l) => <li key={l}>{l}</li>)}</ul>
    </>
  );
}
