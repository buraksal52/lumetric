import { useEffect, useState } from "react";
import { api, type Normalization } from "../api/client";
import { plain, xlm } from "../copy";

/** NORM-01: estimated cost per 1 XLM of volume and per payer address, from the stored estimate. Not shown as a number when it cannot be determined. */
export function NormalizationPanel({ id }: { id: string }) {
  const [n, setN] = useState<Normalization | null>(null);
  useEffect(() => { api.normalization(id).then(setN, () => undefined); }, [id]);
  if (!n) return null;
  return (
    <>
      {n.scenario_note && <p className="note warn">{plain(n.scenario_note)}</p>}
      <dl className="rows">
        {n.items.map((i) => (
          <div key={i.id}><dt>{i.label}</dt><dd>{i.value === null ? `Cannot be determined${i.reason ? `: ${plain(i.reason)}` : ""}` : i.unit === "stroops" ? xlm(i.value) : `${i.value} ${i.unit}`}</dd></div>
        ))}
      </dl>
    </>
  );
}
