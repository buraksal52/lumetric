import type { CoverageReport } from "../api/client";
import { stamp, words } from "../format";

/** COV-UI: what the collection reached, separate from any scenario assumption. */
export function CoveragePanel({ report }: { report?: CoverageReport }) {
  if (!report) return <p className="note">No coverage report was stored for this analysis.</p>;
  const w = report.examined_window, l = report.ledger_range;
  return (
    <div className="three">
      <div className="box observed">
        <h4>Reached</h4>
        <ul className="list">
          <li>Status: <span className={`badge ${report.status}`}>{report.status}</span></li>
          {report.requested_period && <li>Requested: {stamp(report.requested_period.start)} → {stamp(report.requested_period.end_exclusive)} (end excluded)</li>}
          {w && <li>Records seen from {w.oldest_record_at ? stamp(w.oldest_record_at) : "—"} to {w.newest_record_at ? stamp(w.newest_record_at) : "—"}; stopped: {words(w.stop_reason)}</li>}
          <li>{report.pagination.records_seen} records on {report.pagination.pages_fetched} page(s) (page limit {report.pagination.page_limit ?? "—"}, page cap {report.pagination.max_pages ?? "—"})</li>
          <li>Ledger range: {l.min !== null ? `${l.min} – ${l.max}` : "unavailable"} ({words(l.status)})</li>
          <li>Period ended when collected: {report.period_ended_at_collection === null ? "unknown" : report.period_ended_at_collection ? "yes" : "no"}</li>
        </ul>
        <p className="hint">{report.complete_means}</p>
      </div>
      <div className="box assumed">
        <h4>Relationships</h4>
        <ul className="list">
          {report.funders ? <li>Funders: {report.funders.observed} observed, {report.funders.unknown} unknown, {report.funders.not_looked_up} not looked up</li> : <li>Funders: not looked up</li>}
          {report.fee_payers ? <li>Fees: {report.fee_payers.fee_known} of {report.fee_payers.transactions_total} transactions known, {report.fee_payers.fee_unknown} unknown, {report.fee_payers.not_looked_up} not looked up</li> : <li>Fees: not looked up</li>}
          {Object.entries(report.limits.relationships).map(([k, v]) => <li key={k}>Limit {words(k)}: {v}</li>)}
        </ul>
      </div>
      <div className="box missing">
        <h4>Problems and gaps</h4>
        {report.reasons.length + report.errors.length + report.unknown_fields.length + report.unsupported.length === 0
          ? <p>Nothing was reported missing.</p>
          : <ul className="list">
              {report.reasons.map((r) => <li key={r}>{r}</li>)}
              {report.errors.filter((e) => !report.reasons.includes(e)).map((e) => <li key={e}>error: {e}</li>)}
              {report.unknown_fields.map((f) => <li key={f}>unknown field: {f}</li>)}
              {report.unsupported.map((f) => <li key={f}>unsupported, not counted: {f}</li>)}
            </ul>}
      </div>
    </div>
  );
}
