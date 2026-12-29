import { useEffect, useState } from "react";
import { api, type Glossary } from "../api/client";
import { filterEntries, groupEntries } from "../glossaryView";

/** GLOS-02: every glossary entry, searchable and grouped Observed / Assumed / Decision. Works without an analysis. */
export function GlossaryPage({ focus }: { focus?: string }) {
  const [g, setG] = useState<Glossary | null>(null);
  const [error, setError] = useState("");
  const [q, setQ] = useState("");
  useEffect(() => { api.glossary().then(setG, (e) => setError(e.message)); }, []);
  useEffect(() => { if (g && focus) document.getElementById(`gloss-${focus}`)?.scrollIntoView({ block: "start" }); }, [g, focus]);
  if (error) return <p className="note error" role="alert">{error}</p>;
  if (!g) return <p className="loading">Loading the glossary…</p>;
  const groups = groupEntries(filterEntries(g.entries, q));
  return (
    <>
      <div className="section-head"><h2>Glossary</h2><p>Plain definitions of what the report shows. Observed values are read from the network, assumed values are choices, and unknown values are never filled in. Glossary v{g.version}.</p></div>
      <label className="field"><span>Search</span><input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="for example: reserve, fee, coverage" /></label>
      {groups.length === 0 && <p className="note">No entry matches “{q}”.</p>}
      {groups.map(({ group, rows }) => (
        <section key={group} className="gloss-group" aria-label={g.groups[group]}>
          <h3>{g.groups[group]}</h3>
          {rows.map(([k, e]) => (
            <article key={k} id={`gloss-${k}`} className={`gloss-entry${focus === k ? " focus" : ""}`}>
              <h4>{e.label}</h4>
              <p>{e.short}</p>
              <p><i>Why it matters.</i> {e.why}</p>
              <details>
                <summary>Details</summary>
                <p><i>Measures.</i> {e.measures}</p>
                <p><i>Calculated.</i> {e.calculated}</p>
                <p><i>How to read it.</i> {e.read}</p>
                <p><i>It does not mean.</i> {e.not_mean}</p>
              </details>
            </article>
          ))}
        </section>
      ))}
    </>
  );
}
