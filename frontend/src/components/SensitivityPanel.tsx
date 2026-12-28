import { useState, type FormEvent } from "react";
import { api, type Scenario, type Sensitivity } from "../api/client";
import { units, words } from "../format";
import { Help } from "./Help";

const PARAMS = [
  { name: "base_fee_stroops_per_operation", label: "Fee per operation (stroops)", integer: true },
  { name: "annual_opportunity_rate", label: "Annual rate (fraction, 0.05 = 5%)" },
  { name: "lock_days", label: "Funds locked (days)" },
  { name: "other_nonrecoverable_stroops", label: "Other expenditure (stroops)", integer: true },
  { name: "external_service_stroops", label: "Other external services (stroops)", integer: true },
  { name: "account_acquisition_stroops_per_account", label: "Cost per payer account (stroops)", integer: true },
];

export function SensitivityPanel({ id, scenario }: { id: string; scenario: Scenario }) {
  const current: Record<string, unknown> = { ...scenario.cost_parameters, lock_days: (scenario.plan as unknown as { parameters: { lock_days: string | null } }).parameters.lock_days };
  const [draft, setDraft] = useState<Record<string, string>>({});
  const [out, setOut] = useState<Sensitivity | null>(null);
  const [error, setError] = useState("");

  async function recalc(e: FormEvent) {
    e.preventDefault();
    setError("");
    const changes: Record<string, unknown> = {};
    for (const p of PARAMS) {
      const v = draft[p.name]?.trim();
      if (!v) continue;
      if (!(p.integer ? /^\d+$/ : /^\d+(\.\d+)?$/).test(v)) return setError(`${p.label}: enter a ${p.integer ? "whole" : "positive"} number.`);
      changes[p.name] = p.integer ? Number(v) : v;
    }
    if (!Object.keys(changes).length) return setError("Change at least one value first.");
    try { setOut(await api.sensitivity(id, changes)); } catch (err) { setOut(null); setError((err as Error).message); }
  }

  const max = Math.max(...scenario.costs.components.map((c) => c.amount_stroops ?? 0), 1);
  return (
    <>
      <p className="note">{scenario.statement}</p>
      <p>
        Scenario <span className="mono">{scenario.scenario} v{scenario.scenario_version}</span> · status{" "}
        <span className={`badge ${scenario.status === "complete" ? "complete" : "partial"}`}>{words(scenario.status)}</span><Help k="result_status" /> ·{" "}
        {scenario.plan.total_operations} operations · {units(scenario.plan.locked_capital_stroops)} locked in the scenario asset (recoverable, not a cost)
      </p>
      {scenario.missing_inputs.length > 0 && <p className="note warn">No total: missing {scenario.missing_inputs.map(words).join(", ")}. Enter values below to see what they would imply.</p>}
      <div className="breakdown">
        {scenario.costs.components.map((c) => (
          <div key={c.name} className="cost">
            <span>{words(c.name)} <span className="tag">{words(c.basis)}</span><Help k={c.name} optional /></span>
            <span className="track"><i style={{ width: `${((c.amount_stroops ?? 0) / max) * 100}%` }} /></span>
            <b className="mono">{c.amount_stroops === null ? "unknown" : `${units(c.amount_stroops)} XLM`}</b>
            <small>{c.formula}{c.note && ` — ${c.note}`}</small>
          </div>
        ))}
        <div className="cost total"><span>Estimated total<Help k="estimated_total" /></span><span /><b className="mono">{scenario.estimated_total_stroops === null ? "not reported" : `${units(scenario.estimated_total_stroops)} XLM`}</b></div>
      </div>

      <h4>What if a parameter were different?<Help k="sensitivity_delta" /></h4>
      <form className="grid" onSubmit={recalc} noValidate>
        {PARAMS.map((p) => (
          <label key={p.name}>{p.label}
            <input inputMode="decimal" value={draft[p.name] ?? ""} placeholder={current[p.name] == null ? "not set" : `now ${current[p.name]}`}
              onChange={(e) => setDraft({ ...draft, [p.name]: e.target.value })} />
          </label>
        ))}
        <button className="btn primary">Recalculate <span aria-hidden>»</span></button>
      </form>
      {error && <p className="note error" role="alert">{error}</p>}
      {out && (
        <div className="result-flash" key={JSON.stringify(out.changed)}>
          <p className="big">
            {out.original_total_stroops === null ? "not reported" : units(out.original_total_stroops)} → <b>{out.new.estimated_total_stroops === null ? "not reported" : `${units(out.new.estimated_total_stroops)} XLM`}</b>
            {out.delta_stroops !== null && <span className="mono"> ({out.delta_stroops >= 0 ? "+" : ""}{units(out.delta_stroops)})</span>}
          </p>
          <ul className="list">{out.changed.map((c) => <li key={c.name}>{words(c.name)}: {c.before === "None" ? "not set" : c.before} → {c.after}</li>)}{out.notes.map((n) => <li key={n}>{n}</li>)}</ul>
          <p className="hint">The saved analysis is unchanged.</p>
        </div>
      )}
      <details>
        <summary>Warnings, feasibility and limitations</summary>
        <ul className="list">
          {scenario.warnings.map((w) => <li key={w}>{w}</li>)}
          {scenario.plan.feasibility.map((f) => <li key={f.item}><span className="tag">{words(f.status)}</span> {f.item}: {f.note}</li>)}
          {scenario.plan.limitations.map((l) => <li key={l}>{l}</li>)}
        </ul>
      </details>
    </>
  );
}
