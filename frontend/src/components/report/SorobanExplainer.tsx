import record from "../../data/soroban_testnet.json";
import { short, units } from "../../format";
import { Fold, Section } from "./ui";

/**
 * HACK-06: what the optional Soroban step is and what it is not. Nothing here sends a transaction, and the page does not
 * check the network when it opens: the transactions are a dated record, read back from Horizon on the day it was made.
 */
export function SorobanExplainer() {
  return (
    <Section id="soroban" title="Optional: record the result on Soroban (Testnet)">
      <Fold summary="How it works, who is trusted, and a recorded run">
        <ol className="path">
          <li><b>Off chain.</b> Lumetric collects payments and computes the estimate. The contract sees none of this.</li>
          <li><b>One attestor signs.</b> A single account named when the campaign is created submits the estimate together with the hash of the evidence file and a policy hash.</li>
          <li><b>On chain.</b> The contract checks that the attestor signed, that the period has ended, that the submitted target, period, policy hash and unit match the campaign, and that the attestation has not expired. It compares the submitted cost with the reward. It can then release the reward to the beneficiary, or refund the creator after the deadline.</li>
        </ol>
        <p><b>Trust model.</b> You trust the attestor. The contract does not verify the payment history, the model or the calculation, and it cannot tell whether the evidence behind the hash is right. A wrong or biased attestation would be accepted. A cost above the reward can block a payout for an address that is behaving ordinarily, so a false positive is a real cost.</p>
        <p><b>Scope.</b> Testnet only. Mainnet analysis in this tool is read-only and never reaches a contract. This page has no button that sends anything.</p>
        <h3>A recorded Testnet run</h3>
        <p className="badge label">Recorded {record.recorded_on}. The links below are to the public network records; the page does not re-check them when it opens.</p>
        <p>Contract <span className="mono break">{record.contract_id}</span>. The estimate for the target {short(record.analysis_target)} over {record.analysis_period[0].replace("T", " ").replace("Z", " UTC")} to {record.analysis_period[1].replace("T", " ").replace("Z", " UTC")} (cost {units(record.attested_cost_stroops)} XLM) was attested and then claimed by a throwaway beneficiary. A second attestation, an attestation with a wrong policy hash and a second claim were refused in simulation and left no transaction.</p>
        <ul className="list">
          {record.transactions.map((t) => (
            <li key={t.hash} className="break">{t.step.replace("_", " ")}, ledger {t.ledger}, {t.created_at.replace("T", " ").replace("Z", " UTC")}, {t.successful ? "successful" : "failed"}: <a href={`${record.horizon}/transactions/${t.hash}`} target="_blank" rel="noreferrer">{t.hash}</a></li>
          ))}
        </ul>
        <p className="hint">{record.note}</p>
      </Fold>
    </Section>
  );
}
