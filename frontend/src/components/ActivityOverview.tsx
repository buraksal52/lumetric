import type { Analysis } from "../api/client";
import { assetLabel, units, words } from "../format";
import { Help } from "./Help";
import { useCountUp } from "./motion";

function Metric({ label, k, value, format, hint, tone = "" }: { label: string; k: string; value: number | null; format?: (n: number) => string; hint: string; tone?: string }) {
  const shown = useCountUp(value ?? 0);
  return (
    <div className={`metric ${tone}`}>
      <span>{label}<Help k={k} /></span>
      <strong>{value === null ? "unknown" : (format ?? ((n) => n.toLocaleString("en-US")))(shown)}</strong>
      <small>{hint}</small>
    </div>
  );
}

export function ActivityOverview({ rec, asset }: { rec: Analysis; asset: string }) {
  const act = rec.result?.observations?.activity;
  const sc = rec.result?.scenario;
  const unit = assetLabel(asset);
  const observed = rec.result?.data_quality?.coverage === "complete" ? "observed" : "observed · partial data";
  return (
    <div className="metrics">
      <Metric k="volume" label={`Volume (${unit})`} value={act?.volume_stroops ?? null} format={(n) => units(n)} hint={observed} />
      <Metric k="payment_count" label="Payments" value={act?.payment_count ?? null} hint={observed} />
      <Metric k="unique_payers" label="Payer addresses" value={act?.distinct_payers ?? null} hint={`${observed} · addresses, not people`} />
      <Metric
        tone="accent" k="estimated_total" label="Scenario estimate (XLM)" value={sc?.estimated_total_stroops ?? null} format={(n) => units(n)}
        hint={sc ? `${words(sc.status)} · one plan, not a minimum` : "no scenario result"}
      />
    </div>
  );
}
