import { useEffect, useState, type FormEvent } from "react";
import { api, type MonteCarlo, type MonteCarloDefaults } from "../api/client";
import { units, words } from "../format";

/** MODEL-10: a cost range from seeded uniform distributions. The bounds are editable example assumptions, not market data. */
export function MonteCarloPanel({ id }: { id: string }) {
  const [defaults, setDefaults] = useState<MonteCarloDefaults | null>(null);
  const [draft, setDraft] = useState<Record<string, { low: string; high: string }>>({});
  const [seed, setSeed] = useState("0");
  const [samples, setSamples] = useState("1000");
  const [out, setOut] = useState<MonteCarlo | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.monteCarloDefaults(id).then((d) => {
      setDefaults(d); setSeed(String(d.seed)); setSamples(String(d.samples));
      setDraft(Object.fromEntries(Object.entries(d.distributions).map(([k, v]) => [k, { low: v.low, high: v.high }])));
    }, (e) => setError(e.message));
  }, [id]);

  async function run(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (!/^\d+$/.test(seed.trim())) return setError("The seed must be a whole number.");
    if (!/^\d+$/.test(samples.trim()) || +samples < 1 || +samples > (defaults?.max_samples ?? 5000)) return setError(`Samples must be a whole number from 1 to ${defaults?.max_samples ?? 5000}.`);
    const distributions = Object.fromEntries(Object.entries(draft).map(([k, v]) => [k, { kind: "uniform", low: v.low.trim(), high: v.high.trim() }]));
    setBusy(true);
    try { setOut(await api.monteCarlo(id, { seed: Number(seed), samples: Number(samples), distributions })); }
    catch (err) { setOut(null); setError((err as Error).message); }
    finally { setBusy(false); }
  }

  if (!defaults) return error ? <p className="note warn">Cost range is not available for this analysis: {error}</p> : <p className="loading">Loading cost range…</p>;
  const xlm = (n: number | null | undefined) => (n === null || n === undefined ? "—" : `${units(n)} XLM`);
  return (
    <>
      <h4>Sampled cost range</h4>
      <p className="note">Each parameter below is drawn uniformly between the bounds you set, with a fixed seed, and the same plan is re-costed each time. The bounds are example assumptions you can edit; they are not market data and not observed values.</p>
      <form onSubmit={run} className="form-grid">
        {Object.entries(draft).map(([k, v]) => (
          <div key={k} className="field">
            <label>{words(k)}</label>
            <span className="inline">
              <input aria-label={`${words(k)} low`} value={v.low} onChange={(e) => setDraft({ ...draft, [k]: { ...v, low: e.target.value } })} />
              <span> to </span>
              <input aria-label={`${words(k)} high`} value={v.high} onChange={(e) => setDraft({ ...draft, [k]: { ...v, high: e.target.value } })} />
            </span>
          </div>
        ))}
        <div className="field"><label>Seed</label><input aria-label="Seed" value={seed} onChange={(e) => setSeed(e.target.value)} /></div>
        <div className="field"><label>Samples</label><input aria-label="Samples" value={samples} onChange={(e) => setSamples(e.target.value)} /></div>
        <button className="btn primary" disabled={busy}>{busy ? "Running…" : "Show range"}</button>
      </form>
      {error && <p className="note error" role="alert">{error}</p>}
      {out && (
        <div aria-live="polite">
          {out.percentiles ? (
            <div className="scroll"><table>
              <thead><tr><th>Lowest sample</th>{Object.keys(out.percentiles).map((k) => <th key={k}>{k.toUpperCase()}</th>)}<th>Highest sample</th><th>Mean</th></tr></thead>
              <tbody><tr>
                <td className="mono">{xlm(out.min_stroops)}</td>
                {Object.values(out.percentiles).map((v, i) => <td key={i} className="mono">{xlm(v)}</td>)}
                <td className="mono">{xlm(out.max_stroops)}</td><td className="mono">{xlm(out.mean_stroops)}</td>
              </tr></tbody>
            </table></div>
          ) : <p className="note warn">No sample produced an estimate: {out.notes[out.notes.length - 1]}</p>}
          <p className="hint">These percentiles are outputs of the model under the distributions above. They are not the probability of a real-world attack, not an empirical confidence interval and not an expected cost.</p>
          <p className="hint">Seed {out.seed}, {out.samples} samples ({out.samples_with_estimate} with an estimate). Original estimate: {xlm(out.original_total_stroops)}. {out.statement}</p>
        </div>
      )}
    </>
  );
}
