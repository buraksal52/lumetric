import { useState, type FormEvent } from "react";
import { api, type PlanComparison } from "../api/client";
import { label, plain, shift } from "../copy";
import { toStroops, units } from "../format";

/** PLANCMP-UI: compare the available plans on this analysis' observation. Plans without inputs show no cost. */
export function PlanComparisonPanel({ id, fetchedReserve = null }: { id: string; fetchedReserve?: number | null }) {
  const [sponsor, setSponsor] = useState("unknown");
  const [reserve, setReserve] = useState(fetchedReserve === null ? "" : units(fetchedReserve).replace(/,/g, ""));
  const [days, setDays] = useState("");
  const [thirdParty, setThirdParty] = useState(true);
  const [recovered, setRecovered] = useState("");
  const [out, setOut] = useState<PlanComparison | null>(null);
  const [error, setError] = useState("");

  async function run(e: FormEvent) {
    e.preventDefault();
    setError("");
    const body: Record<string, unknown> = { sponsored: { sponsor_access: sponsor === "unknown" ? null : sponsor === "yes" } };
    if (reserve.trim() || days.trim()) {
      if (reserve.trim() && toStroops(reserve) === null) return setError("Base reserve: enter an amount in XLM with at most 7 decimals.");
      if (days.trim() && !/^\d+(\.\d+)?$/.test(days.trim())) return setError("Lock days: enter a positive number.");
      body.new_account = { ...(reserve.trim() && { base_reserve_stroops: Number(toStroops(reserve)) }), ...(days.trim() && { lock_days: days.trim() }) };
    }
    if (thirdParty) {
      if (recovered.trim() && !(/^\d+(\.\d+)?$/.test(recovered.trim()) && Number(recovered) <= 100)) return setError("Share recovered: a number between 0 and 100.");
      body.third_party = recovered.trim() ? { recovered_fraction: shift(recovered.trim(), -2) } : {};
    }
    try { setOut(await api.planComparison(id, body)); } catch (err) { setOut(null); setError((err as Error).message); }
  }

  return (
    <>
      <p className="note">Plans are hypothetical and are evaluated on this analysis's observed activity. A plan missing an input shows no cost. This is not a search for the cheapest method.</p>
      <form className="grid" onSubmit={run} noValidate>
        <label>Sponsor available for fees?
          <select value={sponsor} onChange={(e) => setSponsor(e.target.value)}><option value="unknown">not stated</option><option value="yes">yes (stated by you)</option><option value="no">no</option></select>
        </label>
        <label>Base reserve (XLM, new-account plan){fetchedReserve !== null && <small> — pre-filled from the network (fetched from Horizon)</small>}<input inputMode="numeric" value={reserve} onChange={(e) => setReserve(e.target.value)} placeholder="e.g. 0.5" /></label>
        <label>Lock days (new-account plan)<input inputMode="decimal" value={days} onChange={(e) => setDays(e.target.value)} /></label>
        <label><input type="checkbox" checked={thirdParty} onChange={(e) => setThirdParty(e.target.checked)} /> Include third-party target plan</label>
        <label>Share recovered (%, optional)<input inputMode="decimal" value={recovered} onChange={(e) => setRecovered(e.target.value)} placeholder="blank = assume 0%" /></label>
        <button className="btn secondary" type="submit">Compare plans</button>
      </form>
      {error && <p className="note error" role="alert">{error}</p>}
      {out && <ComparisonView out={out} />}
    </>
  );
}

export function ComparisonView({ out }: { out: PlanComparison }) {
  return (
    <>

        <div className="scroll"><table>
          <thead><tr><th>Plan</th><th>Status</th><th>Cost</th><th>Meaning</th><th>Validation</th><th>Missing</th></tr></thead>
          <tbody>{out.rows.map((r) => (
            <tr key={r.plan}>
              <td>{label(r.plan)} (v{r.version})</td>
              <td>{label(r.status)}</td>
              <td className="mono">{r.cost_stroops === null ? "no cost reported" : `${units(r.cost_stroops)} XLM`}</td>
              <td>{label(r.cost_meaning)}</td>
              <td>{label(r.validation)}</td>
              <td>{r.missing_inputs.map(label).join(", ") || "—"}</td>
            </tr>))}</tbody>
        </table></div>
        {out.not_comparable.length > 0 && <ul className="list">{out.not_comparable.map((n) => <li key={n.plan}><b>{label(n.plan)}</b> not compared: {plain(n.reason)}</li>)}</ul>}
        {out.not_evaluated.length > 0 && <p className="hint">Not evaluated (no inputs given): {out.not_evaluated.map(label).join(", ")}.</p>}
        <p>{plain((out.lowest_among_compared ? out.lowest_among_compared.statement : out.note_if_no_lowest) ?? "")} {plain(out.statement)}</p>
    </>
  );
}
