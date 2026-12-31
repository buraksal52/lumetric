import type { Analysis } from "../../api/client";
import { mergeChecks, plain, type Item } from "../../copy";
import { assetLabel } from "../../format";
import { ActivityTimeline } from "../ActivityTimeline";
import { FlowGraph } from "../FlowGraph";
import { ContractTransfersPanel } from "../ContractTransfersPanel";
import { OutgoingPanel } from "../OutgoingPanel";
import { RelationshipSummary } from "../RelationshipSummary";
import { SourcePath } from "./SourcePath";
import { Fold, Loading, Section, useChecks } from "./ui";

function Check({ item, partial }: { item: Item; partial: boolean }) {
  return (
    <li>
      <h3>{item.title}{item.flagged && <span className="badge2">worth a look</span>}</h3>
      <p>{item.sentence}</p>
      {item.rule && <p className="hint">{item.rule}</p>}
      {item.state !== "no_data" && <SourcePath evidence={item.evidence} rule={item.rule} title={item.title} sentence={item.sentence} refs={item.refs} partial={partial} />}
    </li>
  );
}

function Checks({ id }: { id: string }) {
  const { findings, signals } = useChecks(id);
  if (!findings.data || !signals.data) return <Loading error={findings.error || signals.error} what="findings" />;
  const items = mergeChecks(findings.data, signals.data);
  const present = items.filter((i) => i.state === "present").sort((a, b) => Number(b.flagged) - Number(a.flagged));
  const notSeen = items.filter((i) => i.state === "not_seen");
  const noData = items.filter((i) => i.state === "no_data");
  if (!items.length) return <p>No findings: there are no counted payments to describe.</p>;
  const note = findings.data.coverage_note;
  const partial = findings.data.coverage !== "complete";
  return (
    <>
      {note && <p className="note warn">{plain(note)}</p>}
      <p className="hint">A shared creator, fee payer or regular timing does not by itself show common control. An address is not necessarily a person.</p>
      {present.length ? <ul className="plainlist">{present.map((i) => <Check key={i.key} item={i} partial={partial} />)}</ul> : <p>No pattern was seen.</p>}
      <div className="folds">
        {notSeen.length > 0 && <Fold summary={`Not seen (${notSeen.length})`}><ul className="plainlist">{notSeen.map((i) => <Check key={i.key} item={i} partial={partial} />)}</ul></Fold>}
        {noData.length > 0 && <Fold summary={`Too little data to tell (${noData.length})`}><ul className="plainlist">{noData.map((i) => <Check key={i.key} item={i} partial={partial} />)}</ul></Fold>}
        <Fold summary="Technical details">
          <ul className="list">{items.map((i) => <li key={i.key}><b>{i.title}</b><br />{i.raw.join(" ")}<br /><span className="mono">Based on: {i.evidence.join(", ")}</span></li>)}</ul>
          <p>{findings.data.thresholds.note} {signals.data.thresholds.note} Findings version {findings.data.version}, signals version {signals.data.version}.</p>
          <ul className="list">{[...findings.data.limits, ...signals.data.limits].map((l) => <li key={l}>{l}</li>)}</ul>
        </Fold>
      </div>
    </>
  );
}

export function Payments({ rec }: { rec: Analysis }) {
  const req = rec.request, result = rec.result;
  const unit = assetLabel(req.asset.type === "native" ? "native" : `${req.asset.code}:${req.asset.issuer}`);
  const activity = result?.observations?.activity;
  if (rec.status === "failed" || !result || !activity) return <p className="sec">There are no payment results for this analysis.</p>;
  return (
    <>
      <Section id="findings" title="What stands out" help="payer_concentration"><span id="signals" /><Checks id={rec.id} /></Section>
      <Section id="flow" title="Where the money moved" help="funder">
        <FlowGraph result={result} target={req.target} unit={unit} analysisId={rec.id} />
        {result.relationships && <Fold summary="Who created the payer accounts and paid their fees"><RelationshipSummary rel={result.relationships} /></Fold>}
        <OutgoingPanel outgoing={result.outgoing} unit={unit} />
        <ContractTransfersPanel data={result.contract_transfers} unit={unit} />
      </Section>
      <Section id="timeline" title="Day by day" help="daily_series">
        {activity.payment_count === 0
          ? <p>There are no days to chart.{result.data_quality?.coverage !== "complete" && " Collection was partial, so this does not show there were no payments."}</p>
          : <ActivityTimeline activity={activity} unit={unit} partial={result.data_quality?.coverage !== "complete"} />}
      </Section>
    </>
  );
}
