import type { Relationships } from "../api/client";
import { short, units } from "../format";
import { Help } from "./Help";

export function RelationshipSummary({ rel }: { rel: Relationships }) {
  const known = rel.funders.filter((f) => f.status === "observed");
  const unknown = rel.funders.length - known.length + rel.funder_lookups_skipped;
  return (
    <div className="two">
      <div>
        <h4>Account creators (funders)<Help k="funder" /></h4>
        <p><b>{known.length}</b> observed · <b>{unknown}</b> unknown</p>
        <ul className="list">
          {Object.entries(rel.funder_groups).sort((a, b) => b[1] - a[1]).map(([f, n]) => <li key={f}><span className="mono" title={f}>{short(f)}</span> created {n} payer account(s)</li>)}
          {rel.funders.filter((f) => f.status === "unknown").slice(0, 8).map((f) => <li key={f.account}><span className="mono" title={f.account}>{short(f.account)}</span> <span className="tag unknown">unknown</span> {f.reason}</li>)}
        </ul>
      </div>
      <div>
        <h4>Fee payers<Help k="fee_payer" /></h4>
        <p><b>{rel.fee_payers.length}</b> account(s) across {rel.transactions_total} transaction(s)</p>
        <ul className="list">
          {rel.fee_payers.map((f) => <li key={f.fee_account}><span className="mono" title={f.fee_account}>{short(f.fee_account)}</span> paid {units(f.fee_charged_stroops)} XLM over {f.transaction_count} tx{f.fee_bump_transactions > 0 && ` (${f.fee_bump_transactions} fee-bump)`}</li>)}
          {rel.transactions_fee_unknown.length + rel.transactions_not_looked_up > 0 && <li><span className="tag unknown">unknown</span> fee for {rel.transactions_fee_unknown.length + rel.transactions_not_looked_up} transaction(s)</li>}
        </ul>
      </div>
      {rel.notes.map((n) => <p key={n} className="hint wide">{n}</p>)}
    </div>
  );
}
