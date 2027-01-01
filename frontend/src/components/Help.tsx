import { useEffect, useId, useState } from "react";
import { api, type Glossary } from "../api/client";
import { plain } from "../copy";

let cache: Promise<Glossary> | null = null;
export const glossary = () => (cache ??= api.glossary().catch((e) => { cache = null; throw e; }));

/** REPORT-03: a "?" button that opens the glossary entry for one metric (a plain sentence and why it matters; the technical details open under "Details"). */
export function Help({ k, optional = false }: { k: string; optional?: boolean }) {
  const [open, setOpen] = useState(false);
  const [more, setMore] = useState(false);
  const [g, setG] = useState<Glossary | null>(null);
  const [error, setError] = useState("");
  const id = useId();
  useEffect(() => { if (open && !g) glossary().then(setG, (e) => setError(e.message)); }, [open, g]);
  useEffect(() => { if (optional && !g) glossary().then(setG, () => undefined); }, [optional, g]);
  const entry = g?.entries[k];
  if (optional && g && !entry) return null;
  return (
    <span className="gloss">
      <button type="button" className="gloss-btn" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}
        aria-label={`${open ? "Hide" : "Show"} the explanation of ${entry?.label ?? k}`}>{open ? "Close" : "What is this?"}</button>
      {open && (
        <span id={id} className="gloss-panel" role="note">
          {error && <span className="note error">{error}</span>}
          {!error && !g && <span className="loading">Loading…</span>}
          {g && !entry && <span className="note warn">No glossary entry for “{k}”.</span>}
          {entry && <>
            <b>{entry.label}</b>
            <span>{plain(entry.short)}</span>
            <span><i>Why it matters.</i> {plain(entry.why)}</span>
            <button type="button" className="gloss-more" aria-expanded={more} onClick={() => setMore(!more)}>{more ? "Hide details" : "Details"}</button>
            {more && <>
              <span><i>Measures.</i> {plain(entry.measures)}</span>
              <span><i>Calculated.</i> {plain(entry.calculated)}</span>
              <span><i>How to read it.</i> {plain(entry.read)}</span>
              <span><i>It does not mean.</i> {plain(entry.not_mean)}</span>
            </>}
            <a href={`#/glossary/${k}`}>See all definitions</a>
            <small>Glossary v{g?.version}</small>
          </>}
        </span>
      )}
    </span>
  );
}
