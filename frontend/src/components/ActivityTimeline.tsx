import { useState } from "react";
import type { Activity } from "../api/client";
import { count } from "../copy";
import { units } from "../format";

const SERIES = [
  { key: "volume_stroops", label: "Volume" },
  { key: "payment_count", label: "Payments" },
  { key: "distinct_payers", label: "Payer addresses per day" },
] as const;

export function ActivityTimeline({ activity, unit, partial }: { activity: Activity; unit: string; partial: boolean }) {
  const [key, setKey] = useState<(typeof SERIES)[number]["key"]>("volume_stroops");
  const [at, setAt] = useState<number | null>(null);
  const days = activity.daily;
  const fmt = (v: number) => (key === "volume_stroops" ? `${units(v)} ${unit}` : v.toLocaleString("en-US"));
  const max = Math.max(...days.map((d) => d[key]), 0);
  const focus = at === null ? null : days[at];

  return (
    <>
      <div className="toolbar" role="tablist">
        {SERIES.map((s) => <button key={s.key} role="tab" aria-selected={key === s.key} className={`chip ${key === s.key ? "solid" : ""}`} onClick={() => setKey(s.key)}>{s.label}</button>)}
      </div>
      {activity.payment_count === 0 && <p className="note">No payments were observed in this period.{partial && " Collection was partial, so this does not show there were none."}</p>}
      <p className="readout mono" aria-live="polite">{focus ? `${focus.day} · ${fmt(focus[key])}` : `Highest day: ${fmt(max)}. Point at a bar for details.`}</p>
      <div className="bars" key={key} onMouseLeave={() => setAt(null)}>
        {days.map((d, i) => (
          <button key={d.day} className="bar" onMouseEnter={() => setAt(i)} onFocus={() => setAt(i)} aria-label={`${d.day}: ${fmt(d[key])}`}>
            <i style={{ height: max ? `${Math.max(d[key] ? 3 : 0, (d[key] / max) * 100)}%` : 0, animationDelay: `${Math.min(i * 25, 700)}ms` }} />
          </button>
        ))}
      </div>
      <div className="axis mono"><span>{days[0]?.day}</span><span>{count(days.length, "UTC day")}</span><span>{days[days.length - 1]?.day}</span></div>
      <p className="hint">Daily payer counts cannot be added up: the whole period has {count(activity.distinct_payers, "distinct payer address", "distinct payer addresses")}. A spike on its own is not evidence of wrongdoing.</p>
    </>
  );
}
