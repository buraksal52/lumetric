import type { Outgoing } from "../api/client";
import { short, units } from "../format";
import { plain } from "../copy";
import { Term } from "./report/ui";

/** DATA-10: observed payments sent by the target, kept apart from the assumed return steps of a scenario plan. */
export function OutgoingPanel({ outgoing, unit }: { outgoing?: Outgoing; unit: string }) {
  if (!outgoing) {
    return (
      <section className="outgoing" aria-label="Payments sent by the target">
        <h3><Term k="outgoing_payments">Payments sent by the target (observed)</Term></h3>
        <p className="muted">This analysis was made before payments sent by the target were collected; they are unknown, not zero. Run a new analysis to see them.</p>
      </section>
    );
  }
  const o = outgoing;
  const shown = o.operations.slice(0, 8);
  return (
    <section className="outgoing" aria-label="Payments sent by the target">
      <h3><Term k="outgoing_payments">Payments sent by the target (observed)</Term></h3>
      {o.status !== "complete" && <p className="note warn">{plain(o.reason ?? "")}</p>}
      <dl className="rows">
        <div><dt>Payments counted</dt><dd><b>{o.payments_counted}</b></dd></div>
        <div><dt>Sent back to paying addresses</dt><dd>{o.returned_to_payers_stroops !== null ? <b>{units(o.returned_to_payers_stroops)} {unit}</b> : <span className="muted">cannot be determined</span>}</dd></div>
        <div><dt>Sent to other addresses</dt><dd>{o.other_outgoing_stroops !== null ? <b>{units(o.other_outgoing_stroops)} {unit}</b> : <span className="muted">cannot be determined</span>}</dd></div>
        <div><dt><Term k="returned_share">Returned share</Term></dt><dd>{o.returned_share !== null ? <b>{(Number(o.returned_share) * 100).toFixed(2)}%</b> : <span className="muted">cannot be determined</span>}</dd></div>
        <div><dt><Term k="net_remaining_volume">Net remaining volume</Term></dt><dd>{o.net_remaining_stroops !== null ? <b>{units(o.net_remaining_stroops)} {unit}</b> : <span className="muted">cannot be determined</span>}</dd></div>
      </dl>
      {o.net_note && <p className="hint">{plain(o.net_note)}</p>}
      {shown.length > 0 && (
        <ul className="list">
          {shown.map((p) => <li key={p.operation_id}>{p.created_at.slice(0, 16).replace("T", " ")} UTC → <span className="mono" title={p.recipient}>{short(p.recipient)}</span> {units(p.amount_stroops)} {unit}{p.source_url && <> · <a href={p.source_url} target="_blank" rel="noreferrer">source</a></>}</li>)}
          {o.operations.length > shown.length && <li className="muted">{o.operations.length - shown.length} more in the evidence file</li>}
        </ul>
      )}
      <p className="hint">{plain(o.scope)} These are observed payments; the return steps of a scenario plan elsewhere in this report are assumptions.</p>
    </section>
  );
}
