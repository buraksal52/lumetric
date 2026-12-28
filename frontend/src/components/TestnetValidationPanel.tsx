import { useEffect, useState } from "react";
import { api, type TestnetValidation } from "../api/client";
import { Help } from "./Help";

/** MODEL-09: is this plan inside the conditions actually executed on Testnet? Lists the transaction references. */
export function TestnetValidationPanel({ id }: { id: string }) {
  const [v, setV] = useState<TestnetValidation | null>(null);
  useEffect(() => { api.validation(id).then(setV).catch(() => setV(null)); }, [id]);
  if (!v) return null;
  const refs = v.run.plan_transactions;
  return (
    <>
      <h4>Testnet validation<Help k="testnet_validation" /></h4>
      <p><span className={`tag ${v.feasibility_validated ? "" : "unknown"}`}>{v.feasibility_validated ? "inside the tested conditions" : "not validated"}</span> {v.statement}</p>
      {!v.feasibility_validated && <ul className="list">{v.not_validated_because.map((r) => <li key={r}>Not validated because {r}.</li>)}</ul>}
      <details>
        <summary>Tested conditions, what is not covered, and {refs.length} transaction references</summary>
        <p>Tested: {v.tested_conditions.join("; ")}.</p>
        <p>Not covered: {v.not_covered.join("; ")}.</p>
        <p>Expected {v.run.expected.total_operations} operations and {v.run.expected.fee_stroops} stroops in fees; Horizon recorded {v.run.observed.operations} and {v.run.observed.fee_stroops} on {v.run.executed_at.slice(0, 10)} (one run).</p>
        <ul className="list">{refs.map((t) => <li key={t.hash} className="break">{t.seq}. {t.kind}, ledger {t.ledger}, fee {t.fee_charged}: <a href={`${v.run.horizon}/transactions/${t.hash}`}>{t.hash}</a></li>)}</ul>
        <p className="break">Batching probe (3 operations in one transaction, fee {v.run.probes.batching.fee_charged}): <a href={`${v.run.horizon}/transactions/${v.run.probes.batching.hash}`}>{v.run.probes.batching.hash}</a></p>
      </details>
    </>
  );
}
