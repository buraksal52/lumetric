import { useEffect, useState } from "react";
import { api, type Signal, type Signals } from "../api/client";
import { Help } from "./Help";

/** DATA-07: descriptive structural signals. Supporting information only: no score, no colour, no verdict, no labels for addresses. */
const STATE: Record<Signal["status"], string> = { ok: "", too_few_payments: "too few payments", not_determinable: "cannot be determined" };

export function SignalsPanel({ id }: { id: string }) {
  const [s, setS] = useState<Signals | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.signals(id).then(setS, (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note error" role="alert">{error}</p>;
  if (!s) return <p className="loading">Loading signals…</p>;
  if (s.signals.length === 0) return <p className="note">No signals: there are no counted payments to describe.</p>;
  return (
    <>
      {s.coverage_note && <p className="note warn">{s.coverage_note}</p>}
      <ul className="findings">
        {s.signals.map((x) => (
          <li key={x.id}>
            <p><strong>{x.title}</strong>{" "}<span className="tag">{x.status !== "ok" ? STATE[x.status] : x.pattern_present ? "pattern present" : "pattern not seen"}</span></p>
            <p>{x.text}{x.glossary && <Help k={x.glossary} optional />}</p>
            <small className="mono">Based on: {x.evidence.join(", ")}</small>
          </li>
        ))}
      </ul>
      <p className="hint">A pattern counts as present at: round amounts ≥ {Number(s.thresholds.round_amount_share) * 100}% of payments, one UTC hour ≥ {Number(s.thresholds.busiest_hour_share) * 100}% of payments, at least {s.thresholds.min_payments} payments for shares, at least {s.thresholds.min_cluster_size} payers per creator. {s.thresholds.note} Signals version {s.version}.</p>
      <ul className="list">{s.limits.map((l) => <li key={l}>{l}</li>)}</ul>
    </>
  );
}
