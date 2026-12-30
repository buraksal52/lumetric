import type { CoverageReport } from "../api/client";
import { count, label, plain } from "../copy";
import { stamp } from "../format";

/** COV-UI: what the collection reached, separate from any scenario assumption. */
export function CoveragePanel({ report }: { report?: CoverageReport }) {
  if (!report) return <p className="note">No coverage report was stored for this analysis.</p>;
  const w = report.examined_window, l = report.ledger_range;
  return (
    <div className="three3">
      <div className="col">
        <h3>Reached</h3>
        <ul className="list">
          <li>Status: {report.status}</li>
          {report.requested_period && <li>Requested: {stamp(report.requested_period.start)} → {stamp(report.requested_period.end_exclusive)} (end excluded)</li>}
          {w && <li>Records seen from {w.oldest_record_at ? stamp(w.oldest_record_at) : "—"} to {w.newest_record_at ? stamp(w.newest_record_at) : "—"}; stopped: {label(w.stop_reason)}</li>}
          <li>{count(report.pagination.records_seen, "record")} on {count(report.pagination.pages_fetched, "page")} (page limit {report.pagination.page_limit ?? "—"}, page cap {report.pagination.max_pages ?? "—"})</li>
          <li>Ledger range: {l.min !== null ? `${l.min} – ${l.max}` : "unavailable"} ({label(l.status)})</li>
          <li>Period ended when collected: {report.period_ended_at_collection === null ? "unknown" : report.period_ended_at_collection ? "yes" : "no"}</li>
        </ul>
        <p className="hint">{plain(report.complete_means)}</p>
      </div>
      <div className="col">
        <h3>Relationships</h3>
        <ul className="list">
          {report.funders ? <li>Funders: {report.funders.observed} observed, {report.funders.unknown} unknown, {report.funders.not_looked_up} not looked up</li> : <li>Funders: not looked up</li>}
          {report.fee_payers ? <li>Fees: {report.fee_payers.fee_known} of {report.fee_payers.transactions_total} transactions known, {report.fee_payers.fee_unknown} unknown, {report.fee_payers.not_looked_up} not looked up</li> : <li>Fees: not looked up</li>}
          {Object.entries(report.limits.relationships).map(([k, v]) => <li key={k}>Limit: {label(k)}: {v}</li>)}
        </ul>
      </div>
      <div className="col">
        <h3>Problems and gaps</h3>
        {report.reasons.length + report.errors.length + report.unknown_fields.length + report.unsupported.length === 0
          ? <p>Nothing was reported missing.</p>
          : <ul className="list">
              {report.reasons.map((r) => <li key={r}>{plain(r)}</li>)}
              {report.errors.filter((e) => !report.reasons.includes(e)).map((e) => <li key={e}>error: {plain(e)}</li>)}
              {report.unknown_fields.map((f) => <li key={f}>unknown field: {label(f)}</li>)}
              {report.unsupported.map((f) => <li key={f}>unsupported, not counted: {plain(f)}</li>)}
            </ul>}
      </div>
    </div>
  );
}
