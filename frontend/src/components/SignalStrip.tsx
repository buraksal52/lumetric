import { useEffect, useState } from "react";
import { api, type Signals } from "../api/client";

/** FIND-01: one neutral line per signal (present / not seen / cannot be determined). No colour or score; it is supporting information. */
export function SignalStrip({ id, onJump }: { id: string; onJump: (target: string) => void }) {
  const [s, setS] = useState<Signals | null>(null);
  useEffect(() => { api.signals(id).then(setS, () => undefined); }, [id]);
  if (!s || s.signals.length === 0) return null;
  const word = (x: Signals["signals"][number]) => (x.status === "ok" ? (x.pattern_present ? "present" : "not seen") : x.status === "too_few_payments" ? "too little data" : "cannot be determined");
  return (
    <div className="signal-strip" role="group" aria-label="Structural signals at a glance">
      <span className="signal-strip-title">Signals at a glance <small>(supporting information, not a verdict)</small></span>
      <ul>{s.signals.map((x) => <li key={x.id}><button type="button" className="signal-chip" onClick={() => onJump("signals")}>{x.title}: <b>{word(x)}</b></button></li>)}</ul>
    </div>
  );
}
