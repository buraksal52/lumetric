import type { NetworkParameters } from "../api/client";
import { stamp } from "../format";
import { Help } from "./Help";

const ORIGIN: Record<string, string> = { fetched: "fetched from Horizon", manual: "entered by you", not_provided: "not provided", not_fetched: "not fetched" };

/** DATA-06: where the fee and reserve came from. A fetched value is a network setting at one moment, with its source and time. */
export function NetworkParametersPanel({ p }: { p?: NetworkParameters }) {
  if (!p) return null;
  const f = p.fetched;
  return (
    <>
      <h4>Where the fee and reserve came from<Help k="network_parameters" /></h4>
      <ul className="list">
        <li>Base fee per operation: {p.base_fee_stroops_per_operation.value === null ? "not provided" : `${p.base_fee_stroops_per_operation.value} stroops`} <span className="tag">{ORIGIN[p.base_fee_stroops_per_operation.origin]}</span>{p.base_fee_stroops_per_operation.note && <small> — {p.base_fee_stroops_per_operation.note}</small>}</li>
        <li>Base reserve: {p.base_reserve_stroops.value === null ? "not fetched" : `${p.base_reserve_stroops.value} stroops`} <span className="tag">{ORIGIN[p.base_reserve_stroops.origin]}</span></li>
        {f && <li className="break">Source: <a href={f.source_url}>{f.source_url}</a> · ledger {f.ledger_sequence}{f.ledger_closed_at ? ` closed ${stamp(f.ledger_closed_at)}` : ""} · fetched {stamp(f.fetched_at)}</li>}
        {p.error && <li><span className="tag unknown">failed</span> The network parameters could not be fetched: {p.error}. Nothing was substituted.</li>}
      </ul>
    </>
  );
}
