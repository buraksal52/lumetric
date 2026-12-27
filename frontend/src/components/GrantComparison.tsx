import { useState } from "react";
import { grantRatio, units } from "../format";

export function GrantComparison({ estimate, partial }: { estimate: number | null; partial: boolean }) {
  const [reward, setReward] = useState("");
  const [unit, setUnit] = useState("XLM");
  const [rate, setRate] = useState("");
  const other = unit.trim().toUpperCase() !== "XLM";
  const out = reward ? grantRatio(estimate, reward, unit, rate) : null;
  return (
    <>
      <div className="grid">
        <label>Grant or incentive amount<input inputMode="decimal" value={reward} onChange={(e) => setReward(e.target.value)} placeholder="500" /></label>
        <label>Its unit<input value={unit} onChange={(e) => setUnit(e.target.value)} maxLength={12} /></label>
        {other && <label>XLM per 1 {unit || "unit"} (manual)<input inputMode="decimal" value={rate} onChange={(e) => setRate(e.target.value)} /></label>}
      </div>
      {out && !out.ok && <p className="note error" role="alert">{out.reason}</p>}
      {out?.ok && (
        <div className="result-flash">
          <p className="big"><b>{out.percent}</b> — estimate ÷ reward</p>
          <p>{units(estimate)} XLM ÷ {units(Number(out.rewardXlmStroops))} XLM{other && ` (${reward} ${unit} at a manually entered rate of ${rate} XLM, not a verified market price)`}.</p>
          {partial && <p className="note warn">The estimate comes from partial data.</p>}
        </div>
      )}
      <p className="hint">This ratio is not a fraud probability, a certain profit or a safety score.</p>
    </>
  );
}
