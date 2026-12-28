import { useState, type FormEvent } from "react";
import { api, type Decision } from "../api/client";
import { units, words } from "../format";
import { Help } from "./Help";

const BAND_LABEL: Record<Decision["band"], string> = {
  within_policy: "Within policy", caution: "Caution", outside_policy: "Outside policy", cannot_decide: "Cannot decide",
};

/** REPORT-04: reward-to-estimate card. The thresholds are an editable example policy, not a scientific limit; no band is shown when it cannot decide. */
export function DecisionCard({ id, initial }: { id: string; initial?: Decision }) {
  const [reward, setReward] = useState(initial?.inputs.reward_amount ?? "");
  const [unit, setUnit] = useState(initial?.inputs.reward_unit ?? "XLM");
  const [rate, setRate] = useState(initial?.inputs.xlm_per_unit ?? "");
  const [acc, setAcc] = useState(initial?.policy.acceptable_ratio ?? "1");
  const [cau, setCau] = useState(initial?.policy.caution_ratio ?? "0.5");
  const [out, setOut] = useState<Decision | null>(initial ?? null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const other = unit.trim().toUpperCase() !== "XLM";

  async function run(e: FormEvent) {
    e.preventDefault();
    setError("");
    const dec = /^\d+(\.\d{1,7})?$/;
    const ratio = /^\d+(\.\d+)?$/;
    if (!dec.test(reward.trim())) return setError("Reward: enter a number with at most 7 decimals.");
    if (!unit.trim()) return setError("Enter the reward unit.");
    if (other && rate.trim() && !ratio.test(rate.trim())) return setError("Rate: enter a positive number.");
    if (!ratio.test(acc.trim()) || !ratio.test(cau.trim()) || Number(cau) <= 0 || Number(cau) > Number(acc)) return setError("Thresholds: 0 < caution ratio ≤ acceptable ratio (1 = 100%).");
    setBusy(true);
    try {
      setOut(await api.decision(id, {
        reward_amount: reward.trim(), reward_unit: unit.trim(), ...(other && rate.trim() ? { xlm_per_unit: rate.trim() } : {}),
        policy: { acceptable_ratio: acc.trim(), caution_ratio: cau.trim() },
      }));
    } catch (err) { setOut(null); setError((err as Error).message); } finally { setBusy(false); }
  }
  const xlm = (n: number | null) => (n === null ? "—" : `${units(n)} XLM`);

  return (
    <>
      <p className="note">Enter the reward you are considering. This card compares it with the estimate for one plan. It is decision support, not a fraud verdict.</p>
      <form className="grid" onSubmit={run} noValidate>
        <label>Reward or incentive amount<input inputMode="decimal" value={reward} onChange={(e) => setReward(e.target.value)} placeholder="500" /></label>
        <label>Its unit<input value={unit} onChange={(e) => setUnit(e.target.value)} maxLength={12} /></label>
        {other && <label>XLM per 1 {unit || "unit"} (entered by hand)<input inputMode="decimal" value={rate} onChange={(e) => setRate(e.target.value)} /></label>}
        <button className="btn primary" disabled={busy} aria-busy={busy}>Compare <span aria-hidden>»</span></button>
      </form>
      <details>
        <summary>Example policy thresholds (editable)</summary>
        <div className="grid">
          <label>Acceptable ratio (1 = 100%)<input inputMode="decimal" value={acc} onChange={(e) => setAcc(e.target.value)} /></label>
          <label>Caution ratio<input inputMode="decimal" value={cau} onChange={(e) => setCau(e.target.value)} /></label>
        </div>
        <p className="hint">{out?.policy.note ?? "Example policy: the thresholds are editable defaults chosen for illustration, not a scientific limit."} Ratio = estimated total ÷ reward.</p>
      </details>
      {error && <p className="note error" role="alert">{error}</p>}
      {out && (
        <div className="result-flash decision" aria-live="polite">
          <p><span className={`band ${out.band}`}>{BAND_LABEL[out.band]}</span><Help k="decision_band" /></p>
          <p className="big">{out.summary}</p>
          {out.band === "cannot_decide" && out.reasons.length > 1 && <ul className="list">{out.reasons.slice(1).map((r) => <li key={r}>{r}</li>)}</ul>}
          {out.band !== "cannot_decide" && (
            <div className="metrics">
              <div className="metric"><span>Estimate ÷ reward<Help k="grant_ratio" /></span><strong>{out.ratio_percent}</strong><small>{units(out.estimate_stroops)} ÷ {xlm(out.reward_xlm_stroops)}</small></div>
              <div className="metric"><span>Net margin, under assumptions<Help k="net_margin" /></span><strong>{(out.net_margin_stroops ?? 0) >= 0 ? "+" : "−"}{units(Math.abs(out.net_margin_stroops ?? 0))}</strong><small>XLM · reward − estimate</small></div>
              <div className="metric"><span>Supported reward ceiling<Help k="reward_ceiling" /></span><strong>{units(out.supported_reward_ceiling_stroops)}</strong><small>XLM · at ratio {out.policy.acceptable_ratio}</small></div>
            </div>
          )}
          {out.net_margin_statement && <p className="hint">{out.net_margin_statement}</p>}
          <ul className="list">{out.limits.map((l) => <li key={l}>{l}</li>)}</ul>
          <p className="hint">Policy used: acceptable ratio {out.policy.acceptable_ratio}, caution ratio {out.policy.caution_ratio} ({words(out.policy.kind)}); recorded in the evidence file.</p>
        </div>
      )}
    </>
  );
}
