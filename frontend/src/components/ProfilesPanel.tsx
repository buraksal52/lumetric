import { useEffect, useState } from "react";
import { api, type Profiles } from "../api/client";
import { units, words } from "../format";

/** MODEL-08: low / base / high example parameter sets, evaluated through the sensitivity mechanism. Not market data. */
export function ProfilesPanel({ id }: { id: string }) {
  const [p, setP] = useState<Profiles | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.profiles(id).then(setP, (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note warn">Attacker profiles are not available for this analysis: {error}</p>;
  if (!p) return <p className="loading">Loading profiles…</p>;
  const xlm = (n: number | null) => (n === null ? "no total" : `${units(n)} XLM`);
  return (
    <>
      <h4>Example attacker profiles</h4>
      <p className="note">{p.note}</p>
      <div className="scroll"><table>
        <thead><tr><th>Profile</th><th>Estimated total</th><th>Change from the original</th><th>Parameters set</th></tr></thead>
        <tbody>{p.profiles.map((r) => (
          <tr key={r.name}>
            <td><b>{r.label}</b><br /><small>{r.description}</small></td>
            <td className="mono">{xlm(r.estimated_total_stroops)}{r.missing_inputs.length > 0 && <small> missing: {r.missing_inputs.map(words).join(", ")}</small>}</td>
            <td className="mono">{r.delta_stroops === null ? "—" : `${r.delta_stroops >= 0 ? "+" : "−"}${units(Math.abs(r.delta_stroops))} XLM`}</td>
            <td><small>{Object.entries(r.changes).map(([k, v]) => `${words(k)} = ${v}`).join("; ")}</small></td>
          </tr>))}</tbody>
      </table></div>
      <p className="hint">Original estimate: {xlm(p.original_total_stroops)}. {p.statement}</p>
    </>
  );
}
