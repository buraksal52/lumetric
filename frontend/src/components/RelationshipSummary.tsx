import type { Relationships } from "../api/client";
import { short, units } from "../format";
import { count, plain } from "../copy";
import { Term } from "./report/ui";

export function RelationshipSummary({ rel }: { rel: Relationships }) {
  const known = rel.funders.filter((f) => f.status === "observed");
  const unknown = rel.funders.length - known.length + rel.funder_lookups_skipped;
  return (
    <div className="two">
      <div>
        <h3>Account creators</h3>
        <p><b>{known.length}</b> observed · <b>{unknown}</b> unknown</p>
        <ul className="list">
          {Object.entries(rel.funder_groups).sort((a, b) => b[1] - a[1]).map(([f, n]) => <li key={f}><span className="mono" title={f}>{short(f)}</span> created {count(n, "payer account")}</li>)}
          {rel.funders.filter((f) => f.status === "unknown").slice(0, 8).map((f) => <li key={f.account}><span className="mono" title={f.account}>{short(f.account)}</span> unknown: {plain(f.reason ?? "")}</li>)}
        </ul>
      </div>
      <div>
        <h3><Term k="fee_payer">Fee payers</Term></h3>
        <p>{count(rel.fee_payers.length, "account")} across {count(rel.transactions_total, "transaction")}</p>
        <ul className="list">
          {rel.fee_payers.map((f) => <li key={f.fee_account}><span className="mono" title={f.fee_account}>{short(f.fee_account)}</span> paid {units(f.fee_charged_stroops)} XLM over {count(f.transaction_count, "transaction")}{f.fee_bump_transactions > 0 && ` (${f.fee_bump_transactions} fee-bump)`}</li>)}
          {rel.transactions_fee_unknown.length + rel.transactions_not_looked_up > 0 && <li>Fee unknown for {count(rel.transactions_fee_unknown.length + rel.transactions_not_looked_up, "transaction")}</li>}
        </ul>
      </div>
      {rel.notes.map((n) => <p key={n} className="hint wide">{plain(n)}</p>)}
    </div>
  );
}
