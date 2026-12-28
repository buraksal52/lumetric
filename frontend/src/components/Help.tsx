import { useEffect, useId, useState } from "react";
import { api, type Glossary } from "../api/client";

let cache: Promise<Glossary> | null = null;
const load = () => (cache ??= api.glossary().catch((e) => { cache = null; throw e; }));

/** REPORT-03: a "?" button that opens the glossary entry for one metric (what it measures, how it is calculated, how to read it, what it does not mean). */
export function Help({ k, optional = false }: { k: string; optional?: boolean }) {
  const [open, setOpen] = useState(false);
  const [g, setG] = useState<Glossary | null>(null);
  const [error, setError] = useState("");
  const id = useId();
  useEffect(() => { if (open && !g) load().then(setG, (e) => setError(e.message)); }, [open, g]);
  useEffect(() => { if (optional && !g) load().then(setG, () => undefined); }, [optional, g]);
  const entry = g?.entries[k];
  if (optional && g && !entry) return null;
  return (
    <span className="gloss">
      <button type="button" className="gloss-btn" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}
        aria-label={`${open ? "Hide" : "Show"} the explanation of ${entry?.label ?? k}`}>?</button>
      {open && (
        <span id={id} className="gloss-panel" role="note">
          {error && <span className="note error">{error}</span>}
          {!error && !g && <span className="loading">Loading…</span>}
          {g && !entry && <span className="note warn">No glossary entry for “{k}”.</span>}
          {entry && <>
            <b>{entry.label}</b>
            <span><i>Measures.</i> {entry.measures}</span>
            <span><i>Calculated.</i> {entry.calculated}</span>
            <span><i>How to read it.</i> {entry.read}</span>
            <span><i>It does not mean.</i> {entry.not_mean}</span>
            <small>Glossary v{g?.version}</small>
          </>}
        </span>
      )}
    </span>
  );
}
