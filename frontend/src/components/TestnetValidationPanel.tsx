import { useEffect, useState } from "react";
import { api, type TestnetValidation } from "../api/client";
import { plain, xlm } from "../copy";
import { Fold } from "./report/ui";

/** MODEL-09: is this plan inside the conditions actually executed on Testnet? Lists the transaction references. */
export function TestnetValidationPanel({ id }: { id: string }) {
  const [v, setV] = useState<TestnetValidation | null>(null);
  useEffect(() => { api.validation(id).then(setV).catch(() => setV(null)); }, [id]);
  if (!v) return <p>No Testnet validation is available for this analysis.</p>;
  const refs = v.run.plan_transactions;
  return (
    <>
      <p><strong>{v.feasibility_validated ? "Inside the tested conditions." : "Not validated."}</strong> {plain(v.statement)}</p>
      {!v.feasibility_validated && <ul className="list">{v.not_validated_because.map((r) => <li key={r}>Not validated because {plain(r)}.</li>)}</ul>}
      <div className="folds"><Fold summary={`Tested conditions, what is not covered, and ${refs.length} transaction references`}>
        <p>Tested: {plain(v.tested_conditions.join("; "))}.</p>
        <p>Not covered: {plain(v.not_covered.join("; "))}.</p>
        <p>Expected {v.run.expected.total_operations} operations and {xlm(v.run.expected.fee_stroops)} in fees; Horizon recorded {v.run.observed.operations} and {xlm(v.run.observed.fee_stroops)} on {v.run.executed_at.slice(0, 10)} (one run).</p>
        <ul className="list">{refs.map((t) => <li key={t.hash} className="break">{t.seq}. {plain(t.kind)}, ledger {t.ledger}, fee {xlm(t.fee_charged)}: <a href={`${v.run.horizon}/transactions/${t.hash}`}>{t.hash}</a></li>)}</ul>
        <p className="break">Batching probe (3 operations in one transaction, fee {xlm(v.run.probes.batching.fee_charged)}): <a href={`${v.run.horizon}/transactions/${v.run.probes.batching.hash}`}>{v.run.probes.batching.hash}</a></p>
      </Fold></div>
    </>
  );
}
