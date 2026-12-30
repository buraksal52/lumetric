import { useEffect, useState } from "react";
import { api, type Trace } from "../api/client";
import { label as words, plain, xlm } from "../copy";
import { units } from "../format";

/** TRACE-UI: how the total is built. Unknown stays unknown; observed and estimated fees stay apart. */
export function TracePanel({ id }: { id: string }) {
  const [t, setT] = useState<Trace | null | undefined>(undefined);
  const [error, setError] = useState("");
  useEffect(() => { api.trace(id).then(setT, (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note error" role="alert">{error}</p>;
  if (t === undefined) return <p className="loading">Loading trace…</p>;
  if (t === null) return <p className="note">There is no scenario, so there is nothing to trace.</p>;
  return <TraceView t={t} />;
}

export function TraceView({ t }: { t: Trace }) {
  const amt = (n: number | null) => (n === null ? "unknown" : `${units(n)} XLM`);
  const fc = t.fee_comparison;
  return (
    <>
      <p className="note">All steps are hypothetical. {t.reconciliation.components_sum_equals_total === null ? "No total is reported, so no sum check applies." : t.reconciliation.components_sum_equals_total ? "The components add up to the reported total." : "The components do not add up to the total."}</p>
      <h3>Steps</h3>
      <ol className="list">{t.steps.map((s) => <li key={s.index}>{s.index}. {words(s.kind)} — {s.operation_count} {s.operation_count === 1 ? "operation" : "operations"}, fee {s.fee_stroops === null ? "unknown" : xlm(s.fee_stroops)}</li>)}</ol>
      <h3>Components</h3>
      {t.components.map((c) => (
        <div key={c.name} className="cost">
          <span>{words(c.name)}</span><span />
          <b className="mono">{amt(c.amount)}</b>
          <small>{plain(c.formula)}. Uses steps {c.uses_step_indexes.join(", ") || "none"}; assumptions {c.uses_assumptions.map(words).join(", ") || "none"}.
            {Object.entries(c.intermediate).map(([k, v]) => ` ${words(k)} = ${/stroops/.test(k) && /^\d+(\.\d+)?$/.test(v) ? xlm(v) : plain(v)};`)}
            {c.missing_inputs.length > 0 && ` Missing: ${c.missing_inputs.map(words).join(", ")}.`}</small>
        </div>
      ))}
      {t.unknown_inputs.length > 0 && <>
        <h3>Unknown inputs</h3>
        <ul className="list">{t.unknown_inputs.map((u) => <li key={u.input}>{words(u.input)}: {plain(u.state)}. {plain(u.effect)}</li>)}</ul>
      </>}
      <h3>Fees: observed and estimated are different things</h3>
      <ul className="list">
        <li>Observed (target's incoming transactions): {fc.observed ? `${xlm(fc.observed.fee_charged_stroops)} over ${fc.observed.transactions_with_known_fee} of ${fc.observed.transactions_total} transactions${fc.observed.complete ? "" : " (incomplete)"}` : "not available"}</li>
        <li>Estimated for the whole hypothetical plan: {fc.scenario_estimated ? (fc.scenario_estimated.fee_stroops === null ? "unknown" : `${xlm(fc.scenario_estimated.fee_stroops)} for ${fc.scenario_estimated.total_operations} operations`) : "not available"}</li>
      </ul>
      <p className="hint">{plain(fc.note)}</p>
    </>
  );
}
