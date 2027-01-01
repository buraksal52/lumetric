// Payments, Cost and Evidence. A visited tab stays mounted, so what was typed or compared there is not lost.
import { useState } from "react";
import { api, type Analysis, type Decision } from "../api/client";
import type { Tab } from "../copy";
import { longDate } from "../copy";
import { assetLabel, short, stamp, units } from "../format";
import { DecisionCard } from "../components/DecisionCard";
import { Cost } from "../components/report/Cost";
import { Covers } from "../components/report/Covers";
import { Evidence } from "../components/report/Evidence";
import { NextSteps } from "../components/report/NextSteps";
import { Payments } from "../components/report/Payments";
import { Section } from "../components/report/ui";
import { missingItems } from "./missing";
import { unitOf } from "./scene";

const ROWS = 50;

function PaymentTable({ rec }: { rec: Analysis }) {
  const [all, setAll] = useState(false);
  const ops = rec.result?.observations?.operations ?? [];
  const unit = unitOf(rec);
  if (!ops.length) return null;
  const shown = all ? ops : ops.slice(0, ROWS);
  return (
    <section className="sec" id="list">
      <h2>{ops.length === 1 ? "The one payment" : `All ${ops.length.toLocaleString("en-US")} payments`}</h2>
      <div className="scroll">
        <table>
          <thead><tr><th>Order</th><th>Payer</th><th className="n">Amount</th></tr></thead>
          <tbody>
            {shown.map((o, i) => (
              <tr key={o.operation_id}>
                <td>{i + 1}</td>
                <td title={`${o.payer}, ${stamp(o.created_at)}`}>{o.source_url ? <a href={o.source_url} target="_blank" rel="noreferrer">{short(o.payer)}</a> : short(o.payer)}</td>
                <td className="n">{units(o.amount_stroops)} {unit}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {ops.length > ROWS && <p><button type="button" className="link" onClick={() => setAll(!all)}>{all ? `Show the first ${ROWS}` : `Show all ${ops.length.toLocaleString("en-US")}`}</button></p>}
    </section>
  );
}

function CostTab({ rec }: { rec: Analysis }) {
  const [band, setBand] = useState<Decision["band"] | null>(rec.result?.decision?.band ?? null);
  return (
    <>
      <Cost rec={rec} />
      {rec.status !== "failed" && rec.result && (
        <>
          <Section id="decision" title="Check a reward" help="decision_band"><DecisionCard id={rec.id} initial={rec.result.decision} onBand={setBand} /></Section>
          <NextSteps id={rec.id} band={band} />
        </>
      )}
    </>
  );
}

function EvidenceTab({ rec }: { rec: Analysis }) {
  const req = rec.request;
  const unit = assetLabel(req.asset.type === "native" ? "native" : `${req.asset.code}:${req.asset.issuer}`);
  const [copied, setCopied] = useState("");
  const [error, setError] = useState("");
  const missing = missingItems(rec);
  const copy = () => navigator.clipboard.writeText(req.target).then(() => (setCopied("Copied"), setTimeout(() => setCopied(""), 2000)), () => setCopied("Copying was blocked by the browser"));
  async function download() {
    try {
      const blob = new Blob([JSON.stringify(await api.evidence(rec.id), null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `evidence-${rec.id}.json`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) { setError((e as Error).message); }
  }
  return (
    <>
      <Evidence rec={rec}>
      <section className="sec analysed">
        <h2>What was analyzed</h2>
        <p className="break">{req.target}</p>
        <p>{req.network === "public" ? "Public network (Mainnet), read-only" : "Testnet"} · {unit} · {longDate(req.start)} to {longDate(req.end)} UTC{req.label ? ` · Label: ${req.label}` : ""}</p>
        <div className="row">
          <button type="button" className="btn soft" onClick={copy}>{copied || "Copy address"}</button>
          <button type="button" className="btn soft" onClick={download}>Download evidence (JSON)</button>
          <a className="link" href={`#/share/${rec.id}`}>Share link</a>
        </div>
        {error && <p className="err" role="alert">{error}</p>}
        {missing.length > 0 && <p className="note warn"><b>Incomplete.</b> {missing.join(" ")}</p>}
      </section>
      </Evidence>
      <Covers rec={rec} />
    </>
  );
}

export function TabPages({ rec, tab }: { rec: Analysis; tab: Tab }) {
  const [seen, setSeen] = useState<Set<Tab>>(new Set([tab]));
  if (!seen.has(tab)) setSeen(new Set([...seen, tab]));
  return (
    <>
      {(["payments", "cost", "evidence"] as const).filter((t) => seen.has(t)).map((t) => (
        <div key={t} id={`panel-${t}`} role="tabpanel" aria-labelledby={`tab-${t}`} className="tabpage" hidden={t !== tab}>
          {t === "payments" ? <><PaymentTable rec={rec} /><Payments rec={rec} /></> : t === "cost" ? <CostTab rec={rec} /> : <EvidenceTab rec={rec} />}
        </div>
      ))}
    </>
  );
}
