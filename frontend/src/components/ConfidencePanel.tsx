import { useEffect, useState } from "react";
import { api, type Confidence } from "../api/client";
import { Help } from "./Help";

/** REPORT-06: how well the estimate is supported. It is not a probability of fraud. */
export function ConfidencePanel({ id }: { id: string }) {
  const [c, setC] = useState<Confidence | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.confidence(id).then(setC, (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note error" role="alert">{error}</p>;
  if (!c) return <p className="loading">Loading…</p>;
  return (
    <>
      <p><span className={`conf ${c.label}`}>{c.label} confidence</span><Help k="confidence_level" /></p>
      {c.reasons.length > 0
        ? <><p>What lowered it:</p><ul className="list">{c.reasons.map((r) => <li key={r.code}><span className="tag">caps at {r.caps_at}</span> {r.text}</li>)}</ul></>
        : <p>Nothing lowered it: complete data, a complete result, no assumed parameters and a validated plan.</p>}
      <p className="hint">{c.statement} Rules version {c.version}.</p>
    </>
  );
}
