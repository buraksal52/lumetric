import type { ContractTransfers } from "../api/client";
import { short, units } from "../format";

/** DATA-05: contract (SAC) transfers seen in the target's feed. Observed, listed separately, never counted as payments. */
export function ContractTransfersPanel({ data, unit }: { data?: ContractTransfers; unit: string }) {
  if (!data) {
    return (
      <section className="outgoing" aria-label="Contract transfers">
        <h4>Contract transfers (observed, not counted as payments)</h4>
        <p className="muted">This analysis was made before contract transfers were looked at; they are unknown, not zero.</p>
      </section>
    );
  }
  const shown = data.transfers.slice(0, 8);
  return (
    <section className="outgoing" aria-label="Contract transfers">
      <h4>Contract transfers (observed, not counted as payments)</h4>
      {data.status !== "complete" && <p className="note warn">{data.reason}</p>}
      <dl className="norm-list">
        <div><dt>Transfers to the target</dt><dd><b>{data.transfers_to_target}</b> · {units(data.to_target_total_stroops)} {unit}</dd></div>
        <div><dt>Transfers from the target</dt><dd><b>{data.transfers_from_target}</b> · {units(data.from_target_total_stroops)} {unit}</dd></div>
        <div><dt>Contract operations not interpreted</dt><dd><b>{data.not_interpreted_operations}</b></dd></div>
      </dl>
      {shown.length > 0 && (
        <ul className="list">
          {shown.map((t) => <li key={t.transfer_id}>{t.created_at.slice(0, 16).replace("T", " ")} UTC · <span className="mono" title={t.sender}>{short(t.sender)}</span> → <span className="mono" title={t.recipient}>{short(t.recipient)}</span> {units(t.amount_stroops)} {unit}{t.source_url && <> · <a href={t.source_url} target="_blank" rel="noreferrer">source</a></>}</li>)}
          {data.transfers.length > shown.length && <li className="muted">{data.transfers.length - shown.length} more in the evidence file</li>}
        </ul>
      )}
      <p className="hint">{data.scope} {data.limits[0]}</p>
    </section>
  );
}
