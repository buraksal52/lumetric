import { useEffect, useState } from "react";
import { api, isTerminal, type Analysis } from "../api/client";
import { assetLabel, stamp, words } from "../format";
import { ActivityOverview } from "./ActivityOverview";
import { ActivityTimeline } from "./ActivityTimeline";
import { CoveragePanel } from "./CoveragePanel";
import { ConfidencePanel } from "./ConfidencePanel";
import { DecisionCard } from "./DecisionCard";
import { DataQualityPanel } from "./DataQualityPanel";
import { FindingsPanel } from "./FindingsPanel";
import { SignalsPanel } from "./SignalsPanel";
import { SignalStrip } from "./SignalStrip";
import { NormalizationPanel } from "./NormalizationPanel";
import { FlowGraph } from "./FlowGraph";
import { OutgoingPanel } from "./OutgoingPanel";
import { FollowUpQuestions } from "./FollowUpQuestions";
import { Help } from "./Help";
import { PlanComparisonPanel } from "./PlanComparisonPanel";
import { PlayerPanel } from "./PlayerPanel";
import { Reveal } from "./motion";
import type { ReactNode } from "react";
import { TestnetValidationPanel } from "./TestnetValidationPanel";
import { NetworkParametersPanel } from "./NetworkParametersPanel";
import { ProfilesPanel } from "./ProfilesPanel";
import { RelationshipSummary } from "./RelationshipSummary";
import { SensitivityPanel } from "./SensitivityPanel";
import { TracePanel } from "./TracePanel";

const STAGES = ["queued", "collecting", "analyzing", "done"];
/** UI-06: the details below the decision card. Each says which question it informs; only those that bear on the reward decision start open. */
const DETAILS: { id: string; chip: string }[] = [
  { id: "data-quality", chip: "Known, assumed, missing" }, { id: "cost", chip: "Cost" }, { id: "flow", chip: "Flow" }, { id: "signals", chip: "Signals" }, { id: "timeline", chip: "Timeline" },
  { id: "coverage", chip: "Coverage" }, { id: "trace", chip: "Trace" }, { id: "player", chip: "Plan steps" }, { id: "plans", chip: "Plans" }, { id: "questions", chip: "Questions" },
];

function Asks({ children }: { children: ReactNode }) {
  return <p className="asks">Helps answer: {children}</p>;
}

function Detail({ id, title, asks, help, open = false, children }: { id: string; title: string; asks: string; help?: string; open?: boolean; children: ReactNode }) {
  return (
    <Reveal id={id} className="panel fold">
      <details open={open}>
        <summary><h2>{title}</h2><span className="asks">Helps answer: {asks}</span></summary>
        {help && <p className="help-row"><Help k={help} /></p>}
        {children}
      </details>
    </Reveal>
  );
}

function jump(id: string) {
  const el = document.getElementById(id);
  const d = el?.querySelector("details");
  if (d) d.open = true;
  el?.scrollIntoView({ behavior: "smooth" });
}

export function Report({ id }: { id: string }) {
  const [rec, setRec] = useState<Analysis | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let stop = false, timer = 0;
    const load = () => api.get(id).then((r) => {
      if (stop) return;
      setRec(r); setError("");
      if (!isTerminal(r.status)) timer = window.setTimeout(load, 900);
    }, (e) => !stop && setError(e.message));
    load();
    return () => { stop = true; clearTimeout(timer); };
  }, [id]);

  async function download() {
    try {
      const blob = new Blob([JSON.stringify(await api.evidence(id), null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `evidence-${id}.json`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) { setError((e as Error).message); }
  }

  if (!rec) return <main className="page"><div className="panel">{error ? <p className="note error" role="alert">{error}</p> : <p className="loading">Loading analysis…</p>}<a href="#/history">Back to history</a></div></main>;

  const done = isTerminal(rec.status);
  const stage = done ? 3 : STAGES.indexOf(rec.status);
  const { request: req, result } = rec;
  const asset = req.asset.type === "native" ? "native" : `${req.asset.code}:${req.asset.issuer}`;
  const unit = assetLabel(asset);
  const activity = result?.observations?.activity;
  const sc = result?.scenario;
  const failedRun = rec.status === "failed";

  return (
    <>
      <header className="report-head">
        <div className="wrap">
          <p className="eyebrow mono">{req.network} · {unit} · {stamp(req.start)} → {stamp(req.end)}</p>
          <h1 className="mono break">{req.target}</h1>
          <p><span className={`badge ${rec.status}`}>{rec.status}</span></p>
          {!done && (
            <ol className="progress" aria-label="Progress">{STAGES.map((s, i) => <li key={s} className={i < stage ? "past" : i === stage ? "now" : ""}>{s}</li>)}</ol>
          )}
          {rec.status === "failed" && <p className="note error" role="alert">The analysis failed: {rec.error}. No results are shown as if they were real. <a href="#/">Try again</a></p>}
          {rec.status === "partial" && <p className="note warn" role="alert">Partial result: {rec.error}</p>}
          {error && <p className="note error" role="alert">{error}</p>}
          {req.label && <p className="note"><strong>Label:</strong> {req.label}</p>}
          {req.network === "public" && <p className="note">Public network (Mainnet), read-only: this analysis only reads public data. The contract and attestation flow never run on Mainnet.</p>}
          {done && rec.status !== "failed" && <ActivityOverview rec={rec} asset={asset} />}
          {done && <div className="chips">
            <button className="btn primary" onClick={download}>Download evidence JSON <span aria-hidden>↓</span></button>
            <a className="btn secondary" href={`#/share/${rec.id}`}>Shareable view</a>
            <a className="btn secondary" href="#/">New analysis</a>
          </div>}
        </div>
      </header>

      {done && result && (
        <main className="page">
          {!failedRun && <>
            {activity && <SignalStrip id={rec.id} onJump={jump} />}
            <Reveal id="decision" className="panel"><h2>Reward against the estimate</h2><Asks>Is the reward large compared with the cost of imitating this activity?</Asks><DecisionCard id={rec.id} initial={result.decision} /></Reveal>
            <Reveal id="findings" className="panel"><h2>Key findings</h2><Asks>What stands out in the observed payments?</Asks><FindingsPanel id={rec.id} /></Reveal>
            <Reveal id="confidence" className="panel"><h2>How well the estimate is supported</h2><Asks>How far can the estimate be relied on?</Asks><ConfidencePanel id={rec.id} /></Reveal>
          </>}
          <nav className="jump" aria-label="Details">{DETAILS.filter((d) => !failedRun || ["data-quality", "coverage"].includes(d.id)).filter((d) => (d.id !== "flow" && d.id !== "signals" && d.id !== "timeline" && d.id !== "plans") || activity).filter((d) => !["cost", "trace", "player"].includes(d.id) || sc).map((d) => <button key={d.id} className="chip" onClick={() => jump(d.id)}>{d.chip}</button>)}</nav>
          <Detail id="data-quality" title="What we know, assume and miss" asks="What is measured, what is assumed and what is missing behind the numbers above?" help="data_quality" open>
            <DataQualityPanel result={result} />
          </Detail>
          {!failedRun && sc && <Detail id="cost" title="What imitating it would cost" asks="What does the estimate consist of, and how sensitive is it to the assumptions?" help="estimated_total" open>
            <NormalizationPanel id={rec.id} />
            <SensitivityPanel id={rec.id} scenario={sc} />
            <NetworkParametersPanel p={result.network_parameters} />
            {result.scenario && <TestnetValidationPanel id={rec.id} />}
            <ProfilesPanel id={rec.id} />
          </Detail>}
          {!failedRun && activity && <Detail id="flow" title="Where the money moved" asks="Do the payments come from many separate addresses or from a few linked ones?">
            <FlowGraph result={result} target={req.target} unit={unit} />
            {result.relationships && <RelationshipSummary rel={result.relationships} />}
            <OutgoingPanel outgoing={result.outgoing} unit={unit} />
          </Detail>}
          {!failedRun && activity && <Detail id="signals" title="Structural signals" asks="Which structural patterns appear in the collected payments? (supporting information only)">
            <SignalsPanel id={rec.id} />
          </Detail>}
          {!failedRun && activity && <Detail id="timeline" title="Day by day" asks="Is the activity steady or concentrated in a few days?" help="daily_series">
            <ActivityTimeline activity={activity} unit={unit} partial={result.data_quality?.coverage !== "complete"} />
          </Detail>}
          <Detail id="coverage" title="What the collection reached" asks="Does the data cover the whole period and all supported payments?" help="data_quality">
            <CoveragePanel report={result.coverage_report} />
          </Detail>
          {!failedRun && sc && <Detail id="trace" title="How the total is built" asks="How was the estimated total calculated, step by step?"><TracePanel id={rec.id} /></Detail>}
          {!failedRun && sc && <Detail id="player" title="Step through the plan" asks="What would the hypothetical imitation plan do?"><PlayerPanel id={rec.id} /></Detail>}
          {!failedRun && activity && <Detail id="plans" title="Compare plans" asks="Would a different plan change the estimate?"><PlanComparisonPanel id={rec.id} fetchedReserve={result.network_parameters?.base_reserve_stroops.origin === "fetched" ? result.network_parameters.base_reserve_stroops.value : null} /></Detail>}
          {!failedRun && <Detail id="questions" title="Questions worth asking" asks="What should be asked of the address's operator next?"><FollowUpQuestions id={rec.id} /></Detail>}
          <p className="hint">Analysis {rec.id} · {words(rec.status)} · created {stamp(rec.created_at)}. This report supports a decision; it is not a fraud verdict.</p>
        </main>
      )}
    </>
  );
}
