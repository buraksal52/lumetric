import { useEffect, useRef, useState } from "react";
import type { Analysis } from "../../api/client";
import { label, longDate, plain } from "../../copy";
import { assetLabel } from "../../format";
import { AddressMark } from "../AddressMark";

/** What is incomplete about this result, in words; empty when nothing is. */
export function missingItems(rec: Analysis): string[] {
  const q = rec.result?.data_quality, sc = rec.result?.scenario;
  const out: string[] = [];
  if (rec.status === "failed") out.push(`The analysis failed: ${plain(rec.error ?? "no reason recorded")}. No results are shown as if they were real.`);
  else {
    if ((q && q.coverage !== "complete") || (rec.status === "partial" && !sc?.missing_inputs.length))
      out.push(`Not all payments were collected: ${plain(q?.partial_reasons.join("; ") || rec.error || "no reason recorded")}.`);
    if (sc && sc.missing_inputs.length) out.push(`No cost total without: ${sc.missing_inputs.map(label).join(", ")}.`);
  }
  return out;
}

export function ReportHeader({ rec, onDownload }: { rec: Analysis; onDownload: () => void }) {
  const req = rec.request;
  const [full, setFull] = useState(false);
  const [copied, setCopied] = useState("");
  const menu = useRef<HTMLDetailsElement>(null);
  const unit = assetLabel(req.asset.type === "native" ? "native" : `${req.asset.code}:${req.asset.issuer}`);
  const done = rec.status === "complete" || rec.status === "partial" || rec.status === "failed";
  const missing = done ? missingItems(rec) : [];

  useEffect(() => {
    const close = (e: Event) => {
      const m = menu.current;
      if (!m?.open || (e instanceof KeyboardEvent && e.key !== "Escape") || (e instanceof MouseEvent && m.contains(e.target as Node))) return;
      m.open = false;
    };
    document.addEventListener("click", close);
    document.addEventListener("keydown", close);
    return () => { document.removeEventListener("click", close); document.removeEventListener("keydown", close); };
  }, []);

  const copy = () => navigator.clipboard.writeText(req.target).then(() => (setCopied("Copied"), setTimeout(() => setCopied(""), 2000)), () => setCopied("Copying was blocked"));

  return (
    <header className="rhead">
      <div className="rhead-row">
        <AddressMark address={req.target} size={34} />
        <h1><button type="button" className="addr mono" aria-expanded={full} aria-label={`${full ? "Hide" : "Show"} the full address ${req.target}`} onClick={() => setFull(!full)}>{req.target.slice(0, 6)}…{req.target.slice(-6)}</button></h1>
        <button type="button" className="icon-btn" aria-label="Copy address" title="Copy address" onClick={copy}>
          <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><rect x="6" y="6" width="9" height="10" rx="1.5" /><path d="M3 12V3.5A1.5 1.5 0 0 1 4.5 2H11" /></svg>
        </button>
        <span className="copied" role="status">{copied}</span>
        {done && (
          <div className="rhead-actions">
            <a className="btn secondary" href={`#/share/${rec.id}`}>Share</a>
            <details className="menu" ref={menu}>
              <summary className="btn secondary">More</summary>
              <div><button type="button" onClick={() => { menu.current!.open = false; onDownload(); }}>Download evidence (JSON)</button></div>
            </details>
          </div>
        )}
      </div>
      {full && <p className="mono break">{req.target}</p>}
      {req.label?.startsWith("RECORDED DEMO DATA") && <p className="note warn" role="status">Recorded data loaded without network access. It was not collected now. <a href={`#/analysis/${rec.id}/recorded`}>See which evidence file is original</a>.</p>}
      <p className="meta">{req.network === "public" ? "Public network (Mainnet), read-only" : "Testnet"} · {unit} · {longDate(req.start)} to {longDate(req.end)} UTC{req.label ? ` · Label: ${req.label}` : ""}</p>
      {missing.length > 0 && <div className="incomplete" role="alert"><strong>Incomplete.</strong> {missing.join(" ")}{rec.status === "failed" && <> <a href="#/">Try again</a></>}</div>}
    </header>
  );
}
