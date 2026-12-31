import type { Analysis } from "../../api/client";
import { count, label, plain } from "../../copy";
import { assetLabel, short, stamp } from "../../format";
import { Section } from "./ui";

/** A short statement of what the analysis looked at and what it did not, from the stored collection record. */
export function Covers({ rec }: { rec: Analysis }) {
  const req = rec.request, res = rec.result, cov = res?.coverage_report;
  if (!res) return null;
  const unit = assetLabel(req.asset.type === "native" ? "native" : `${req.asset.code}:${req.asset.issuer}`);
  const og = res.outgoing, ct = res.contract_transfers, act = res.observations?.activity;
  const excluded = Object.entries(res.observations?.excluded ?? {}).filter(([, n]) => n > 0);
  const gaps = [...(cov?.reasons ?? []), ...(cov?.unknown_fields ?? []).map((f) => `unknown: ${label(f)}`), ...(cov?.unsupported ?? [])];
  return (
    <Section id="covers" title="What this analysis covers">
      <div className="covers three3">
        <div>
          <h3>Looked at</h3>
          <ul className="list">
            <li>{req.network === "public" ? "Mainnet (read only)" : "Testnet"}, address <span className="mono" title={req.target}>{short(req.target)}</span></li>
            <li>{stamp(req.start)} → {stamp(req.end)} (end excluded), asset {unit}</li>
            <li>Counted: classic payments sent to the target{act ? ` (${count(act.payment_count, "payment")})` : ""}</li>
            <li>Payments sent by the target: {!og ? "not collected for this analysis" : og.status === "complete" ? `${og.payments_counted} counted, shown apart` : "collected only in part"}</li>
            <li>Contract (SAC) transfers: {!ct ? "not collected for this analysis" : `shown apart, never counted as payments (${ct.transfers_to_target} to and ${ct.transfers_from_target} from the target)`}</li>
          </ul>
        </div>
        <div>
          <h3>Not covered</h3>
          <ul className="list">
            <li>Other kinds of operations, such as path payments, account merges or claimable balances, are not counted.</li>
            {excluded.map(([k, n]) => <li key={k}>{count(n, "record")} left out: {label(k)}</li>)}
            <li>Activity outside the period and other assets.</li>
          </ul>
        </div>
        <div>
          <h3>Limits of the collection</h3>
          <ul className="list">
            <li>Collection: {cov?.status ?? res.data_quality?.coverage ?? "unknown"}{cov ? `, ${count(cov.pagination.records_seen, "record")} on ${count(cov.pagination.pages_fetched, "page")}` : ""}</li>
            {gaps.length ? gaps.map((g) => <li key={g}>{plain(g)}</li>) : <li>Nothing was reported missing. That does not make the data complete beyond the stated source.</li>}
            {res.source && <li className="break">Source: {res.source.base_url}{cov?.source.collected_at ? `, collected ${stamp(cov.source.collected_at)}` : ""}</li>}
          </ul>
        </div>
      </div>
    </Section>
  );
}
