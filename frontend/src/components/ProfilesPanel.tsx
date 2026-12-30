import { useEffect, useState } from "react";
import { api, type Profiles } from "../api/client";
import { label, plain, shift } from "../copy";
import { units } from "../format";
import { Fold } from "./report/ui";

/** MODEL-08: low / base / high example parameter sets, evaluated through the sensitivity mechanism. Not market data. */
export function ProfilesPanel({ id }: { id: string }) {
  const [p, setP] = useState<Profiles | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.profiles(id).then(setP, (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note warn">Attacker profiles are not available for this analysis: {error}</p>;
  if (!p) return <p className="loading">Loading profiles…</p>;
  const total = (n: number | null) => (n === null ? "no total" : `${units(n)} XLM`);
  const value = (k: string, v: string | number) =>
    k.includes("rate") ? shift(String(v), 2) + "%" : k.includes("stroops") ? `${units(Number(v))} XLM` : String(v);
  return (
    <>
      <p>{plain(p.note)} {p.original_total_stroops === null ? "Your own analysis has no total yet." : `None of them is your estimate, which is ${total(p.original_total_stroops)}.`}</p>
      <ul className="profiles">
        {p.profiles.map((r) => (
          <li key={r.name}>
            <h3>{r.label}</h3>
            <b>{total(r.estimated_total_stroops)}</b>
            <p>{plain(r.description)}{r.missing_inputs.length > 0 && ` Missing: ${r.missing_inputs.map(label).join(", ")}.`}</p>
          </li>))}
      </ul>
      <div className="folds"><Fold summary="Parameters and change from your estimate">
        <ul className="list">{p.profiles.map((r) => <li key={r.name}><b>{r.label}:</b> {Object.entries(r.changes).map(([k, v]) => `${label(k)} ${value(k, v)}`).join(", ")}{r.delta_stroops !== null && `; ${r.delta_stroops >= 0 ? "+" : "−"}${units(Math.abs(r.delta_stroops))} XLM`}</li>)}</ul>
        <p>{plain(p.statement)}</p>
      </Fold></div>
    </>
  );
}
