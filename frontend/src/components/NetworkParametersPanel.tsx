import type { NetworkParameters } from "../api/client";
import { stamp } from "../format";
import { plain, xlm } from "../copy";

const ORIGIN: Record<string, string> = { fetched: "fetched from Horizon", manual: "entered by you", not_provided: "not provided", not_fetched: "not fetched" };

/** DATA-06: where the fee and reserve came from. A fetched value is a network setting at one moment, with its source and time. */
export function NetworkParametersPanel({ p }: { p?: NetworkParameters }) {
  if (!p) return null;
  const f = p.fetched;
  return (
    <>
      <ul className="list">
        <li>Base fee per operation: {p.base_fee_stroops_per_operation.value === null ? "not provided" : xlm(p.base_fee_stroops_per_operation.value)} ({ORIGIN[p.base_fee_stroops_per_operation.origin]}){p.base_fee_stroops_per_operation.note && <small> {plain(p.base_fee_stroops_per_operation.note)}</small>}</li>
        <li>Base reserve: {p.base_reserve_stroops.value === null ? "not fetched" : xlm(p.base_reserve_stroops.value)} ({ORIGIN[p.base_reserve_stroops.origin]})</li>
        {f && <li className="break">Source: <a href={f.source_url}>{f.source_url}</a> · ledger {f.ledger_sequence}{f.ledger_closed_at ? ` closed ${stamp(f.ledger_closed_at)}` : ""} · fetched {stamp(f.fetched_at)}</li>}
        {p.error && <li>The network parameters could not be fetched: {plain(p.error)}. Nothing was substituted.</li>}
      </ul>
    </>
  );
}
