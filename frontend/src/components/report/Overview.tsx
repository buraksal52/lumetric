import { useState } from "react";
import { api, type Analysis } from "../../api/client";
import { confidenceReason, count, label, mergeChecks, plain, roundXlm, addresses, xlm } from "../../copy";
import { assetLabel, units } from "../../format";
import { DecisionCard } from "../DecisionCard";
import { Fold, Loading, Section, useChecks, useLoad } from "./ui";

/** Below this many payments the page says the sample is small. A display choice, not part of any calculation. */
const SMALL_SAMPLE = 10;

function Answer({ rec, unit }: { rec: Analysis; unit: string }) {
  const confidence = useLoad(() => api.confidence(rec.id), rec.id).data;
  const act = rec.result?.observations?.activity, sc = rec.result?.scenario, q = rec.result?.data_quality;
  const partial = !!q && q.coverage !== "complete";
  const estimate = sc?.estimated_total_stroops ?? null;
  const assumed = (confidence as { factors?: { assumed_parameters?: string[] } } | null)?.factors?.assumed_parameters?.length ?? 0;
  const perAccount = sc?.cost_parameters.account_acquisition_stroops_per_account;
  const assumption = sc?.scenario === "controlled_target"
    ? (perAccount ? `Includes ${xlm(perAccount)} for each new payer account.` : "Assumes the payer accounts already exist.")
    : sc?.assumptions[0]?.statement;

  let headline;
  if (act && act.payment_count === 0) {
    headline = <><h2 className="answer">No payments to imitate were found</h2><p>{partial ? "Collection was incomplete, so this does not show there were none." : "No payment in this asset reached the address in this period."}</p></>;
  } else if (estimate === null) {
    headline = (
      <>
        <h2 className="answer">No cost estimate yet</h2>
        <p>{sc?.missing_inputs.length ? `Missing: ${sc.missing_inputs.map(label).join(", ")}.` : plain(rec.error ?? "There is not enough data to run the plan.")}</p>
        {sc && <p className="add"><a className="btn primary" href={`#/analysis/${rec.id}/what-if`}>Add assumptions</a></p>}
      </>
    );
  } else {
    headline = (
      <>
        <h2 className="answer">Imitating this activity would cost about <em>{roundXlm(estimate)}</em></h2>
        {assumption && <p className="assumption">{plain(assumption)}</p>}
      </>
    );
  }

  return (
    <section id="answer" className="sec answer-sec">
      {headline}
      {act && act.payment_count > 0 && (
        <p>{count(act.payment_count, "payment")}, {unit === "XLM" ? roundXlm(act.volume_stroops) : `${units(act.volume_stroops)} ${unit}`}, from {addresses(act.distinct_payers)}{partial && " (at least; collection was incomplete)"}.
          {act.payment_count < SMALL_SAMPLE && <strong> The sample is small, so patterns may be chance.</strong>}</p>
      )}
      {confidence && act?.payment_count !== 0 && (
        <p className="conf-line"><span className="badge2">{confidence.label} confidence</span> {confidenceReason(confidence, assumed)} <a href={`#/analysis/${rec.id}/confidence`}>See evidence</a></p>
      )}
    </section>
  );
}

function CloserLook({ id, empty }: { id: string; empty: boolean }) {
  const { findings, signals } = useChecks(id);
  const items = mergeChecks(findings.data, signals.data).filter((i) => i.flagged);
  return (
    <Section title="Worth a closer look">
      {empty ? <p>There are no payments to check.</p> : !findings.data || !signals.data ? <Loading error={findings.error || signals.error} what="findings" /> : items.length === 0
        ? <p>No check was flagged. That does not show the activity is genuine.</p>
        : <ul className="plainlist">{items.slice(0, 3).map((i) => <li key={i.key}><h3>{i.title}</h3><p>{i.sentence}</p></li>)}</ul>}
      <p><a href={`#/analysis/${id}/findings`}>See all in Payments{items.length > 3 ? ` (${items.length} flagged)` : ""}</a></p>
    </Section>
  );
}

function Questions({ id }: { id: string }) {
  const { data, error } = useLoad(() => api.questions(id), id);
  const [copied, setCopied] = useState("");
  const qs = data?.questions;
  const copy = () => navigator.clipboard.writeText(qs!.map((q, i) => `${i + 1}. ${plain(q.question)}\n   (${plain(q.observation)})`).join("\n\n"))
    .then(() => setCopied("Copied"), () => setCopied("Copying was blocked by the browser"));
  return (
    <Section id="questions" title="Questions to ask">
      {!qs ? <Loading error={error} what="questions" /> : qs.length === 0 ? <p>There are no observations to base a question on.</p> : (
        <>
          <ol className="qs">{qs.slice(0, 3).map((q) => <li key={q.id}>{plain(q.question)}</li>)}</ol>
          <p><button type="button" className="quiet" onClick={copy}>{copied || "Copy all questions"}</button></p>
          <Fold summary={`What each question is based on${qs.length > 3 ? `, and ${qs.length - 3} more` : ""}`}>
            <ol className="qs">{qs.map((q) => <li key={q.id}>{plain(q.question)}<span className="hint"> Based on: {plain(q.observation)}</span></li>)}</ol>
          </Fold>
        </>
      )}
    </Section>
  );
}

export function Overview({ rec }: { rec: Analysis }) {
  const req = rec.request;
  const unit = assetLabel(req.asset.type === "native" ? "native" : `${req.asset.code}:${req.asset.issuer}`);
  return (
    <>
      <Answer rec={rec} unit={unit} />
      {rec.status !== "failed" && rec.result && (
        <>
          <Section id="decision" title="Check a reward" help="decision_band"><DecisionCard id={rec.id} initial={rec.result.decision} /></Section>
          <CloserLook id={rec.id} empty={rec.result.observations?.activity.payment_count === 0} />
          <Questions id={rec.id} />
          <p className="closing">This is an estimate for one method. It does not show that the activity is fake.</p>
        </>
      )}
    </>
  );
}
