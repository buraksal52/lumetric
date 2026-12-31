import { Covers } from "./Covers";
import { NextSteps } from "./NextSteps";
import { useState } from "react";
import { api, type Analysis, type Decision, type Result } from "../../api/client";
import { confidenceReason, count, label, mergeChecks, plain, roundXlm, addresses, supportOf } from "../../copy";
import { assetLabel, units } from "../../format";
import { DecisionCard } from "../DecisionCard";
import { useTween } from "../motion";
import { Assumption, type Scenario } from "./Assumption";
import { FindingDrawing } from "./drawings";
import { ToScale, type Reward } from "./ToScale";
import { Fold, Loading, Section, useChecks, useLoad } from "./ui";

/** Below this many payments the page says the sample is small. A display choice, not part of any calculation. */
const SMALL_SAMPLE = 10;

/** Estimate support: a rule-based label (stored as High / Medium / Low). Dots are a count of how many support rules held, not a score. */
export function SupportDots({ level, name }: { level: "High" | "Medium" | "Low"; name: string }) {
  const n = level === "High" ? 3 : level === "Medium" ? 2 : 1;
  return (
    <span className="cdots">
      <svg width="34" height="10" viewBox="0 0 34 10" aria-hidden="true">{[0, 1, 2].map((i) => <circle key={i} cx={5 + i * 12} cy="5" r="4" className={i < n ? "full" : ""} />)}</svg>
      Estimate support: {name}
    </span>
  );
}

function Answer({ rec, unit, scenario, onScenario, reward }: {
  rec: Analysis; unit: string; scenario: Scenario | null; onScenario: (s: Scenario | null) => void; reward: Reward | null;
}) {
  const confidence = useLoad(() => api.confidence(rec.id), rec.id).data;
  const act = rec.result?.observations?.activity, sc = rec.result?.scenario, q = rec.result?.data_quality;
  const partial = !!q && q.coverage !== "complete";
  const estimate = scenario?.total ?? sc?.estimated_total_stroops ?? null;
  const tweened = useTween(estimate ?? 0);
  const assumed = (confidence as { factors?: { assumed_parameters?: string[] } } | null)?.factors?.assumed_parameters?.length ?? 0;

  let headline;
  if (act && act.payment_count === 0) {
    headline = <><h2 className="answer">No payments to model were found</h2><p>{partial ? "Collection was incomplete, so this does not show there were none." : "No payment in this asset reached the address in this period."}</p></>;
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
        <h2 className="answer"><span className="lede">Under this hypothetical plan, the selected payment metrics could be reproduced for about</span> <em>{roundXlm(tweened)}</em></h2>
        {sc?.scenario === "controlled_target"
          ? <Assumption rec={rec} scenario={scenario} onScenario={onScenario} />
          : sc?.assumptions[0] && <p className="assumption">{plain(sc.assumptions[0].statement)}</p>}
        <p className="scope">A model estimate for one stated plan. It is not evidence of how the observed payments were made, and not the lowest possible cost.</p>
      </>
    );
  }

  return (
    <section id="answer" className="sec answer-sec">
      <div className="answer-grid">
        <div>
          {headline}
          {act && act.payment_count > 0 && (
            <p>{count(act.payment_count, "payment")}, {unit === "XLM" ? roundXlm(act.volume_stroops) : `${units(act.volume_stroops)} ${unit}`}, from {addresses(act.distinct_payers)}{partial && " (at least; collection was incomplete)"}.
              {act.payment_count < SMALL_SAMPLE && <strong> The sample is small, so patterns may be chance.</strong>}</p>
          )}
          {confidence && act?.payment_count !== 0 && rec.status !== "failed" && (
            <p className="conf-line"><SupportDots level={confidence.label} name={supportOf(confidence)} /> <span className="rule-note">(rule-based, not a probability or a guarantee)</span> {confidenceReason(confidence, assumed)} <a href={`#/analysis/${rec.id}/confidence`}>How this is set</a></p>
          )}
        </div>
        {rec.result && rec.status !== "failed" && <ToScale rec={rec} cost={estimate} reward={reward} />}
      </div>
    </section>
  );
}

function CloserLook({ id, result }: { id: string; result: Result }) {
  const empty = result.observations?.activity.payment_count === 0;
  const { findings, signals } = useChecks(id);
  const items = mergeChecks(findings.data, signals.data).filter((i) => i.flagged);
  return (
    <Section title="Worth a closer look">
      {empty ? <p>There are no payments to check.</p> : !findings.data || !signals.data ? <Loading error={findings.error || signals.error} what="findings" /> : items.length === 0
        ? <p>No check was flagged. That does not show the activity is genuine.</p>
        : <ul className="plainlist">{items.slice(0, 3).map((i) => (
          <li key={i.key} className="look"><div><h3>{i.title}</h3><p>{i.sentence}</p></div><FindingDrawing kind={i.key} result={result} /></li>))}</ul>}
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
  const [scenario, setScenario] = useState<Scenario | null>(null);
  const [reward, setReward] = useState<Reward | null>(null);
  const [band, setBand] = useState<Decision["band"] | null>(rec.result?.decision?.band ?? null);
  return (
    <>
      <Answer rec={rec} unit={unit} scenario={scenario} onScenario={setScenario} reward={reward} />
      {rec.status !== "failed" && rec.result && (
        <>
          <Section id="decision" title="Check a reward" help="decision_band"><DecisionCard id={rec.id} initial={rec.result.decision} scenarioStroops={scenario?.total ?? null} onReward={setReward} onBand={setBand} /></Section>
          <NextSteps id={rec.id} band={band} />
          <CloserLook id={rec.id} result={rec.result} />
          <Covers rec={rec} />
          <Questions id={rec.id} />
          <p className="closing">This is an estimate for one method. It does not show that the activity is fake.</p>
        </>
      )}
    </>
  );
}
