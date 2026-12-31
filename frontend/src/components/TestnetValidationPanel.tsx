import { useEffect, useState } from "react";
import { api, type TestnetValidation } from "../api/client";
import { plain, xlm } from "../copy";
import { Fold } from "./report/ui";

/**
 * MODEL-09 / HACK-05: what was actually executed on Testnet for the plan, next to what the model expected.
 * The run is a record made on the date shown; nothing here was checked live when the page was opened.
 */
export function TestnetValidationPanel({ id }: { id: string }) {
  const [v, setV] = useState<TestnetValidation | null>(null);
  useEffect(() => { api.validation(id).then(setV).catch(() => setV(null)); }, [id]);
  if (!v) return <p>No Testnet validation is available for this analysis.</p>;
  const r = v.run, refs = r.plan_transactions;
  const same = r.expected.total_operations === r.observed.operations && r.expected.fee_stroops === r.observed.fee_stroops;
  return (
    <>
      <p><strong>{v.feasibility_validated ? "Inside the tested conditions." : "Not validated."}</strong> {plain(v.statement)}</p>
      {!v.feasibility_validated && <ul className="list">{v.not_validated_because.map((x) => <li key={x}>Not validated because {plain(x)}.</li>)}</ul>}
      <div className="vcard">
        <p className="badge label">Recorded run, {r.executed_at.slice(0, 10)}. Not checked live when this page was opened.</p>
        <table>
          <thead><tr><th scope="col">One recorded run on Testnet</th><th scope="col" className="r">Model expected</th><th scope="col" className="r">Horizon recorded</th></tr></thead>
          <tbody>
            <tr><th scope="row">Operations</th><td className="r">{r.expected.total_operations}</td><td className="r">{r.observed.operations}</td></tr>
            <tr><th scope="row">Network fees</th><td className="r">{xlm(r.expected.fee_stroops)}</td><td className="r">{xlm(r.observed.fee_stroops)}</td></tr>
          </tbody>
        </table>
        <p className="hint">{same ? "In this one run the recorded counts and fees matched the expectation." : "In this one run the recorded counts or fees differed from the expectation."} That is one run under the conditions below, not a statement about other plans or other times.</p>
        <p className="hint"><b>Cannot be observed on chain:</b> the opportunity cost of locked funds, external services, the price of obtaining accounts, and any cost outside the network. Only the network fees and operation counts above were compared.</p>
      </div>
      <div className="folds"><Fold summary={`Tested conditions, what is not covered, and ${refs.length} transaction references`}>
        <p>Tested: {plain(v.tested_conditions.join("; "))}.</p>
        <p>Not covered: {plain(v.not_covered.join("; "))}.</p>
        <ul className="list">{refs.map((t) => <li key={t.hash} className="break">{t.seq}. {plain(t.kind)}, ledger {t.ledger}, fee {xlm(t.fee_charged)}: <a href={`${r.horizon}/transactions/${t.hash}`} target="_blank" rel="noreferrer">{t.hash}</a></li>)}</ul>
        <p className="break">Batching probe (3 operations in one transaction, fee {xlm(r.probes.batching.fee_charged)}): <a href={`${r.horizon}/transactions/${r.probes.batching.hash}`} target="_blank" rel="noreferrer">{r.probes.batching.hash}</a></p>
        <p className="hint">Other recorded Testnet runs in the repository, not shown here: EXP-02 and EXP-03 (2026-12-27, the controlled-target plan) and the sponsored-fee and new-account probes (MODEL-05/06). They are documents of past runs, not live checks.</p>
      </Fold></div>
    </>
  );
}
