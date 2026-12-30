import { useEffect, useState } from "react";
import { api, type Player } from "../api/client";
import { clampStep } from "../player";
import { label as words, plain, xlm } from "../copy";
import { units } from "../format";

/** PLAY-UI: step through the hypothetical plan. No observed transactions appear here. */
export function PlayerPanel({ id }: { id: string }) {
  const [p, setP] = useState<Player | null>(null);
  const [i, setI] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => { api.plan(id).then(setP, (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note error" role="alert">{error}</p>;
  if (!p) return <p className="loading">Loading plan…</p>;
  return <PlayerView p={p} i={i} setI={setI} />;
}

export function PlayerView({ p, i, setI }: { p: Player; i: number; setI: (n: number) => void }) {
  if (p.step_count === 0) return <p className="note">The plan has no steps.</p>;
  const k = clampStep(i, p.step_count), s = p.steps[k];
  return (
    <>
      <p className="note warn">{plain(p.notice)}</p>
      <div className="chips">
        <button className="btn secondary" onClick={() => setI(k - 1)} disabled={k === 0}>← Previous</button>
        <span className="mono">Step {s.index} of {p.step_count}</span>
        <button className="btn secondary" onClick={() => setI(k + 1)} disabled={k === p.step_count - 1}>Next →</button>
      </div>
      <div>
        <h3>{words(s.kind)} (hypothetical, {words(s.basis)})</h3>
        <p>{plain(s.description)}</p>
        <ul className="list">
          <li>Operations in this step: {s.operation_count}</li>
          <li>Amount moved: {s.amount_stroops === null ? "not applicable" : `${units(s.amount_stroops)} (${s.amount_asset ?? "scenario asset"})`}</li>
          <li>Operations so far: {s.cumulative_operations} of {p.totals.operations}</li>
          <li>Fees so far: {s.cumulative_fee_stroops === null ? "unknown" : xlm(s.cumulative_fee_stroops)} <small>({plain(s.cumulative_fee_note)})</small></li>
          <li>Opportunity cost for this step: not calculated (it is one whole-plan component)</li>
        </ul>
      </div>
      <p className="hint">Plan total: {p.totals.estimated_total_stroops === null ? "not reported" : `${units(p.totals.estimated_total_stroops)} XLM`}. Observed transactions are shown elsewhere in this report, not here.</p>
    </>
  );
}
