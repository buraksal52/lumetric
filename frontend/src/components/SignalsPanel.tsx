import { useEffect, useState } from "react";
import { api, type Signal, type Signals } from "../api/client";
import { Help } from "./Help";

/** DATA-07: descriptive structural signals. Supporting information only: no score, no colour, no verdict, no labels for addresses. */
const STATE: Record<Signal["status"], string> = { ok: "", too_few_payments: "too little data", not_determinable: "cannot be determined" };

const pct = (x: string) => parseFloat((Number(x) * 100).toPrecision(6));

export function SignalsPanel({ id }: { id: string }) {
  const [s, setS] = useState<Signals | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.signals(id).then(setS, (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note error" role="alert">{error}</p>;
  if (!s) return <p className="loading">Loading signals…</p>;
  if (s.signals.length === 0) return <p className="note">No signals: there are no counted payments to describe.</p>;
  const t = s.thresholds;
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
      <p className="hint">A pattern counts as present at: round amounts ≥ {pct(t.round_amount_share)}% of payments; one exact amount ≥ {pct(t.repeat_amount_share)}% (at least {t.repeat_amount_min_count} payments); shared transaction ≥ {pct(t.shared_transaction_share)}%; one ledger ≥ {pct(t.same_close_time_share)}%; one UTC hour ≥ {pct(t.busiest_hour_share)}%; variation of the gaps ≤ {t.gap_cv_max}; one-time payers ≥ {pct(t.payers_paid_once_share)}% (at least {t.min_payers_for_turnover} payers); payer concentration index ≥ {t.hhi_min} of 10,000; fees paid by the target ≥ {pct(t.target_fee_share)}% of at least {t.min_transactions_for_fee} looked-up transactions; at least {t.min_payments} payments for shares; payer clusters of at least {t.min_cluster_size}. {t.note} Signals version {s.version}.</p>
      <ul className="list">{s.limits.map((l) => <li key={l}>{l}</li>)}</ul>
    </>
  );
}
