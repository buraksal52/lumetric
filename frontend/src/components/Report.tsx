import { useEffect, useState } from "react";
import { api, isTerminal, type Analysis } from "../api/client";
import { assetLabel, stamp, words } from "../format";
import { ActivityOverview } from "./ActivityOverview";
import { ActivityTimeline } from "./ActivityTimeline";
import { CoveragePanel } from "./CoveragePanel";
import { DataQualityPanel } from "./DataQualityPanel";
import { FlowGraph } from "./FlowGraph";
import { FollowUpQuestions } from "./FollowUpQuestions";
import { GrantComparison } from "./GrantComparison";
import { PlanComparisonPanel } from "./PlanComparisonPanel";
import { PlayerPanel } from "./PlayerPanel";
import { Reveal } from "./motion";
import { RelationshipSummary } from "./RelationshipSummary";
import { SensitivityPanel } from "./SensitivityPanel";
import { TracePanel } from "./TracePanel";

const STAGES = ["queued", "collecting", "analyzing", "done"];
const SECTIONS = ["Flow", "Timeline", "Data quality", "Cost", "Grant", "Questions", "Coverage", "Trace", "Plan steps", "Plan compare"];
const anchor = (s: string) => s.toLowerCase().replace(/ /g, "-");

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
          {done && rec.status !== "failed" && <ActivityOverview rec={rec} asset={asset} />}
          {done && <div className="chips">
            <button className="btn mint" onClick={download}>Download evidence JSON <span aria-hidden>↓</span></button>
            <a className="btn ghost" href="#/">New analysis</a>
          </div>}
        </div>
      </header>

      {done && result && (
        <main className="page">
          {activity && <nav className="jump">{SECTIONS.map((s) => <button key={s} className="chip" onClick={() => document.getElementById(anchor(s))?.scrollIntoView({ behavior: "smooth" })}>{s}</button>)}</nav>}
          {activity && (
            <Reveal id="flow" className="panel">
              <h2>Where the money moved</h2>
              <FlowGraph result={result} target={req.target} unit={unit} />
              {result.relationships && <RelationshipSummary rel={result.relationships} />}
            </Reveal>
          )}
          {activity && <Reveal id="timeline" className="panel"><h2>Day by day</h2><ActivityTimeline activity={activity} unit={unit} partial={result.data_quality?.coverage !== "complete"} /></Reveal>}
          <Reveal id="data-quality" className="panel"><h2>What we know, assume and miss</h2><DataQualityPanel result={result} /></Reveal>
          {sc && <Reveal id="cost" className="panel"><h2>What imitating it would cost</h2><SensitivityPanel id={rec.id} scenario={sc} /></Reveal>}
          {sc && <Reveal id="grant" className="panel"><h2>Against the grant</h2><GrantComparison estimate={sc.estimated_total_stroops} partial={sc.status !== "complete"} /></Reveal>}
          <Reveal id="questions" className="panel dark-panel"><h2>Questions worth asking</h2><FollowUpQuestions id={rec.id} /></Reveal>
          <Reveal id="coverage" className="panel"><h2>What the collection reached</h2><CoveragePanel report={result.coverage_report} /></Reveal>
          {sc && <Reveal id="trace" className="panel"><h2>How the total is built</h2><TracePanel id={rec.id} /></Reveal>}
          {sc && <Reveal id="plan-steps" className="panel"><h2>The plan, step by step</h2><PlayerPanel id={rec.id} /></Reveal>}
          {activity && <Reveal id="plan-compare" className="panel"><h2>Other plans on the same activity</h2><PlanComparisonPanel id={rec.id} /></Reveal>}
          <p className="hint">Analysis {rec.id} · {words(rec.status)} · created {stamp(rec.created_at)}. This report supports a decision; it is not a fraud verdict.</p>
        </main>
      )}
    </>
  );
}
