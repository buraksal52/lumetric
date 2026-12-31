import { api, type Analysis } from "../../api/client";
import { count, label, plain, SUPPORT, supportOf } from "../../copy";
import { stamp } from "../../format";
import { CoveragePanel } from "../CoveragePanel";
import { TestnetValidationPanel } from "../TestnetValidationPanel";
import { TracePanel } from "../TracePanel";
import { RecordedPanel, isRecorded } from "./RecordedPanel";
import { SorobanExplainer } from "./SorobanExplainer";
import { SupportDots } from "./Overview";
import { Fold, Loading, Section, useLoad } from "./ui";

function ConfidenceDetails({ id }: { id: string }) {
  const { data: c, error } = useLoad(() => api.confidence(id), id);
  if (!c) return <Loading error={error} what="confidence" />;
  return (
    <>
      <p><SupportDots level={c.label} name={supportOf(c)} /></p>
      <p>A rule-based summary of how well the collected data and the stated inputs support the estimate. It starts at Strong and drops for each condition below that applies.</p>
      {c.reasons.length > 0
        ? <ul className="list">{c.reasons.map((r) => (
          <li key={r.code}>{r.code === "feasibility_not_validated"
            ? "The plan engine's own feasibility checklist still has items marked unverified. This is separate from the Testnet run below, which checks only the structure of the plan."
            : plain(r.text)} <span className="hint">Limits estimate support to {SUPPORT[r.caps_at as keyof typeof SUPPORT] ?? r.caps_at}.</span></li>))}</ul>
        : <p>Nothing lowered it: complete data, a complete result, no assumed parameters and a validated plan.</p>}
      <p><strong>What this label is not.</strong> {plain(c.statement)}</p>
      <div className="folds"><Fold summary="What can lower it">
        <ul className="list">
          <li>Data collection that was partial or failed (partial data is never Strong).</li>
          <li>A plan result that is incomplete, or an estimate that could not be made (Limited).</li>
          <li>Cost items that were not provided, so zero is assumed; four or more of them give Limited.</li>
          <li>A conversion rate typed in by hand rather than taken from a market source.</li>
          <li>A plan whose feasibility was not validated for these conditions.</li>
        </ul>
        <p className="hint">The label is the lowest level any applicable rule allows. Rules version {c.version}; the stored codes are High, Medium and Low.</p>
      </Fold></div>
    </>
  );
}

export function Evidence({ rec, onDownload }: { rec: Analysis; onDownload: () => void }) {
  const result = rec.result, q = result?.data_quality, sc = result?.scenario, act = result?.observations?.activity;
  const excluded = Object.entries(result?.observations?.excluded ?? {}).filter(([, n]) => n > 0);
  const missing = [
    ...(q?.partial_reasons ?? []),
    ...(result?.incomplete_reasons ?? []).filter((r) => !q?.partial_reasons.includes(r)),
    ...(q?.unknown_fields ?? []).map((f) => `Unknown for some records: ${label(f)}`),
    ...(q?.unsupported ?? []).map((f) => `Not supported, not counted: ${f}`),
    ...(sc?.missing_inputs ?? []).map((m) => `Not provided: ${label(m)}`),
    ...(sc?.costs.components.filter((c) => c.basis === "assumed" && c.name !== "capital_opportunity_cost" && c.amount_stroops === 0).map((c) => `Not included in the cost: ${label(c.name)}`) ?? []),
  ];
  return (
    <>
      {isRecorded(rec.request.label) && <RecordedPanel id={rec.id} />}
      <Section id="data-quality" title="What this rests on" help="data_quality">
        <div className="three3">
          <div>
            <h3>Measured</h3>
            {q ? <ul className="list">
              <li>{act ? `${count(act.payment_count, "payment")} from ${count(act.distinct_payers, "address", "addresses")}` : "No payments were measured"}</li>
              <li>Collection: {q.coverage}</li>
              <li>{count(q.records_seen, "record")} read on {count(q.pages_fetched, "page")}</li>
              {excluded.map(([k, n]) => <li key={k}>{n} left out: {label(k)}</li>)}
              {!!result?.observations?.duplicates_dropped && <li>{count(result.observations.duplicates_dropped, "duplicate")} dropped</li>}
              {result?.source && <li className="break">Source: {result.source.base_url}</li>}
            </ul> : <p>Nothing was measured.</p>}
          </div>
          <div>
            <h3>Assumed</h3>
            {sc ? <ul className="list">{sc.assumptions.map((a) => <li key={a.name}>{plain(a.statement)}</li>)}</ul> : <p>No scenario was evaluated.</p>}
          </div>
          <div>
            <h3>Missing</h3>
            {missing.length ? <ul className="list">{[...new Set(missing)].map((m) => <li key={m}>{plain(m)}</li>)}</ul> : <p>Nothing was reported missing. That does not make the data complete beyond the stated source.</p>}
          </div>
        </div>
      </Section>
      <Section id="confidence" title="Estimate support" help="confidence_level"><ConfidenceDetails id={rec.id} /></Section>
      {result?.scenario && rec.status !== "failed" && (
        <Section id="validation" title="Testnet validation" help="testnet_validation"><TestnetValidationPanel id={rec.id} /></Section>
      )}
      <section className="sec folds">
        <Fold id="coverage" summary={<h2>What the collection reached</h2>}><CoveragePanel report={result?.coverage_report} /></Fold>
        {sc && rec.status !== "failed" && <Fold id="trace" summary={<h2>How the total is built</h2>}><TracePanel id={rec.id} /></Fold>}
      </section>
      {rec.request.network === "public" && <p>This analysis only read public Mainnet data. The contract and attestation flow never run on Mainnet.</p>}
      <SorobanExplainer />
      <p><button type="button" className="btn secondary" onClick={onDownload}>Download evidence (JSON)</button></p>
      <p className="hint">Analysis {rec.id}, created {stamp(rec.created_at)}. This report supports a decision; it is not a fraud verdict.</p>
    </>
  );
}
