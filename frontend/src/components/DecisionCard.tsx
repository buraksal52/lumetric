import { useEffect, useState, type FormEvent } from "react";
import { api, type Decision } from "../api/client";
import { percent, plain, shift, times, xlm } from "../copy";
import { toStroops, units } from "../format";
import { Fold, Term } from "./report/ui";

const BAND_LABEL: Record<Decision["band"], string> = {
  within_policy: "Within policy", caution: "Caution", outside_policy: "Outside policy", cannot_decide: "Cannot decide",
};

/** REPORT-04: reward against the estimate. The thresholds are an editable example policy, not a scientific limit. */
export function DecisionCard({ id, initial, scenarioStroops = null, onReward, onBand }: {
  id: string; initial?: Decision; scenarioStroops?: number | null; onReward?: (r: { stroops: number; label: string } | null) => void;
  onBand?: (b: Decision["band"] | null) => void;
}) {
  const [reward, setReward] = useState(initial?.inputs.reward_amount ?? "");
  const [unit, setUnit] = useState(initial?.inputs.reward_unit ?? "XLM");
  const [rate, setRate] = useState(initial?.inputs.xlm_per_unit ?? "");
  const [acc, setAcc] = useState(shift(initial?.policy.acceptable_ratio ?? "1", 2));
  const [cau, setCau] = useState(shift(initial?.policy.caution_ratio ?? "0.5", 2));
  const [out, setOut] = useState<Decision | null>(initial ?? null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const other = unit.trim().toUpperCase() !== "XLM";
  // The reward joins the drawing when it can be put on the XLM scale: an XLM amount, or one the card could convert.
  useEffect(() => {
    if (!onReward) return;
    const inXlm = out && (out.inputs.reward_unit.toUpperCase() === "XLM" ? Number(toStroops(out.inputs.reward_amount) ?? 0n) : out.reward_xlm_stroops);
    onReward(out && inXlm ? { stroops: inXlm, label: `${out.inputs.reward_amount} ${out.inputs.reward_unit}` } : null);
  }, [out]);

  useEffect(() => { onBand?.(out?.band ?? null); }, [out]);

  async function run(e: FormEvent) {
    e.preventDefault();
    setError("");
    const dec = /^\d+(\.\d{1,7})?$/;
    const num = /^\d+(\.\d+)?$/;
    if (!dec.test(reward.trim())) return setError("Reward: enter a number with at most 7 decimals.");
    if (!unit.trim()) return setError("Enter the reward unit.");
    if (other && rate.trim() && !num.test(rate.trim())) return setError("Rate: enter a positive number.");
    if (!num.test(acc.trim()) || !num.test(cau.trim()) || Number(cau) <= 0 || Number(cau) > Number(acc)) return setError("Advanced thresholds: the caution level must be above 0 and not above the acceptable level.");
    setBusy(true);
    try {
      setOut(await api.decision(id, {
        reward_amount: reward.trim(), reward_unit: unit.trim(), ...(other && rate.trim() ? { xlm_per_unit: rate.trim() } : {}),
        policy: { acceptable_ratio: shift(acc.trim(), -2), caution_ratio: shift(cau.trim(), -2) },
      }));
    } catch (err) { setOut(null); setError((err as Error).message); } finally { setBusy(false); }
  }
  const x = out && out.band !== "cannot_decide" && out.reward_xlm_stroops && out.estimate_stroops ? times(out.reward_xlm_stroops, out.estimate_stroops) : null;

  return (
    <>
      <form className="reward decision-form" onSubmit={run} noValidate>
        <label>Reward amount<input inputMode="decimal" value={reward} onChange={(e) => setReward(e.target.value)} placeholder="500" /></label>
        <label>Unit<input value={unit} onChange={(e) => setUnit(e.target.value)} maxLength={12} /></label>
        {other && <label>XLM per 1 {unit || "unit"}<input inputMode="decimal" value={rate} onChange={(e) => setRate(e.target.value)} /></label>}
        <button className="btn primary" disabled={busy} aria-busy={busy}>Compare</button>
      </form>
      {error && <p className="note error" role="alert">{error}</p>}
      <div className="decision" aria-live="polite">
        {out && scenarioStroops !== null && out.inputs.reward_unit.toUpperCase() === "XLM" && toStroops(out.inputs.reward_amount)
          ? <p className="verdict">{out.inputs.reward_amount} XLM is about <strong>{times(Number(toStroops(out.inputs.reward_amount)), scenarioStroops) ?? "—"} times</strong> the cost in your scenario. The policy band applies to the saved estimate only.</p>
          : out && x && <p className="verdict">{out.inputs.reward_amount} {out.inputs.reward_unit} is about <strong>{x} times</strong> the estimated cost. <span className="band-word">{BAND_LABEL[out.band]}</span> under the example policy.</p>}
        {scenarioStroops === null && out && out.band === "cannot_decide" && (
          <div className="verdict">
            <p><strong>Cannot compare {out.inputs.reward_amount} {out.inputs.reward_unit} with the estimate.</strong> {plain(out.reasons[0] ?? "The inputs are incomplete.")}</p>
            {out.reasons.length > 1 && <ul className="list">{out.reasons.slice(1).map((r) => <li key={r}>{plain(r)}</li>)}</ul>}
          </div>
        )}
      </div>
      <div className="folds">
        {out && out.band !== "cannot_decide" && (
          <Fold summary="Comparison details">
            <dl className="rows">
              <div><dt><Term k="grant_ratio">Cost as a share of the reward</Term></dt><dd>{out.ratio_percent}</dd></div>
              <div><dt><Term k="net_margin">Reward minus estimated cost</Term></dt><dd>{xlm(out.net_margin_stroops ?? 0)}</dd></div>
              <div><dt><Term k="reward_ceiling">Highest reward the policy supports</Term></dt><dd>{out.supported_reward_ceiling_stroops === null ? "unknown" : `${units(out.supported_reward_ceiling_stroops)} XLM`}</dd></div>
            </dl>
            {out.net_margin_statement && <p>{plain(out.net_margin_statement)}</p>}
            <ul className="list">{out.limits.map((l) => <li key={l}>{plain(l)}</li>)}</ul>
            <p className="hint">Policy used: acceptable at {percent(out.policy.acceptable_ratio)}, caution at {percent(out.policy.caution_ratio)}; recorded in the evidence file.</p>
          </Fold>
        )}
        <Fold summary="Advanced">
          <div className="grid">
            <label>Within policy if the cost is at least (% of reward)<input inputMode="decimal" value={acc} onChange={(e) => setAcc(e.target.value)} /></label>
            <label>Caution if at least (% of reward)<input inputMode="decimal" value={cau} onChange={(e) => setCau(e.target.value)} /></label>
          </div>
          <p className="hint">These are editable example thresholds, not a scientific limit. Press Compare to apply them.</p>
        </Fold>
      </div>
    </>
  );
}
