import { useEffect, useState } from "react";
import { api, type Normalization } from "../api/client";
import { Help } from "./Help";

/** NORM-01: estimated cost per 1 XLM of volume and per payer address, from the stored estimate. Not shown as a number when it cannot be determined. */
export function NormalizationPanel({ id }: { id: string }) {
  const [n, setN] = useState<Normalization | null>(null);
  useEffect(() => { api.normalization(id).then(setN, () => undefined); }, [id]);
  if (!n) return null;
  return (
    <section className="normalization" aria-label="Estimated cost normalized">
      <h3>Per unit of activity<Help k="cost_normalization" /></h3>
      {n.scenario_note && <p className="note warn">{n.scenario_note}</p>}
      <dl className="norm-list">
        {n.items.map((i) => (
          <div key={i.id}><dt>{i.label}</dt><dd>{i.value !== null ? <b>{Number(i.value).toLocaleString("en-US", { maximumFractionDigits: 2 })} {i.unit}</b> : <span className="muted">cannot be determined{i.reason ? `: ${i.reason}` : ""}</span>}</dd></div>
        ))}
      </dl>
      <ul className="list">{n.limits.map((l) => <li key={l}>{l}</li>)}</ul>
    </section>
  );
}
