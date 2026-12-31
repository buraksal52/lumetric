import { useState, type FormEvent } from "react";
import { api, type Scenario, type Sensitivity } from "../api/client";
import { count, label, plain, shift } from "../copy";
import { toStroops, units } from "../format";
import { CostBars } from "./CostBars";
import { Fold, Term } from "./report/ui";

const PARAMS = [
  { name: "base_fee_stroops_per_operation", label: "Fee per operation (XLM)", unit: "xlm" },
  { name: "annual_opportunity_rate", label: "Annual rate (%)", unit: "percent" },
  { name: "lock_days", label: "Days the funds are locked", unit: "plain" },
  { name: "other_nonrecoverable_stroops", label: "Other spending (XLM)", unit: "xlm" },
  { name: "external_service_stroops", label: "External services (XLM)", unit: "xlm" },
  { name: "account_acquisition_stroops_per_account", label: "Cost per new payer account (XLM)", unit: "xlm" },
] as const;

const shown = (value: unknown, unit: string) =>
  value == null || value === "None" ? "not set" : unit === "xlm" ? units(Number(value)) : unit === "percent" ? shift(String(value), 2) + "%" : String(value);

/** The cost components: what each comes to, with the formulas and limits behind a closed group. */
export function CostBreakdown({ scenario, unit }: { scenario: Scenario; unit: string }) {
  // A component nobody provided a value for reads "Not included", not zero.
  const omitted = (c: Scenario["costs"]["components"][number]) =>
    c.basis === "assumed" && c.name !== "capital_opportunity_cost" && c.amount_stroops === 0;
  return (
    <>
      <dl className="rows">
        {scenario.costs.components.map((c) => (
          <div key={c.name}>
            <dt><Term k={c.name}>{cap(label(c.name))}</Term></dt>
            <dd>{omitted(c) ? "Not included" : c.amount_stroops === null ? "Unknown" : `${units(c.amount_stroops)} XLM`}</dd>
          </div>
        ))}
        <div className="sum"><dt>Estimated total</dt><dd>{scenario.estimated_total_stroops === null ? "Not reported" : `${units(scenario.estimated_total_stroops)} XLM`}</dd></div>
      </dl>
      <div className="folds">
        <Fold summary="How this is calculated">
          <p>{plain(scenario.statement)}</p>
          <p>Status: {label(scenario.status)}. {count(scenario.plan.total_operations, "operation")}; {units(scenario.plan.locked_capital_stroops)} {unit} locked for a while (it comes back, so it is not a cost).</p>
          <ul className="list">
            {scenario.costs.components.map((c) => <li key={c.name}><b>{cap(label(c.name))}:</b> {plain(c.formula)}.{c.note && ` ${plain(c.note)}`}</li>)}
          </ul>
          <ul className="list">
            {scenario.warnings.map((w) => <li key={w}>{plain(w)}</li>)}
            {scenario.plan.feasibility.map((f) => <li key={f.item}>{plain(f.item)} ({label(f.status)}): {plain(f.note)}</li>)}
            {scenario.plan.limitations.map((l) => <li key={l}>{plain(l)}</li>)}
          </ul>
        </Fold>
      </div>
    </>
  );
}

const cap = (s: string) => s[0].toUpperCase() + s.slice(1);

export function SensitivityPanel({ id, scenario, unitsNote = "" }: { id: string; scenario: Scenario; unitsNote?: string }) {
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
      if (p.unit === "xlm") {
        const stroops = toStroops(v);
        if (stroops === null) return setError(`${p.label}: enter an amount with at most 7 decimals.`);
        changes[p.name] = Number(stroops);
      } else {
        if (!/^\d+(\.\d+)?$/.test(v)) return setError(`${p.label}: enter a positive number.`);
        changes[p.name] = p.unit === "percent" ? shift(v, -2) : v;
      }
    }
    if (!Object.keys(changes).length) return setError("Change at least one value first.");
    try { setOut(await api.sensitivity(id, changes)); } catch (err) { setOut(null); setError((err as Error).message); }
  }

  const total = (n: number | null) => (n === null ? "not reported" : `${units(n)} XLM`);
  return (
    <>
      <form className="grid" onSubmit={recalc} noValidate>
        {PARAMS.map((p) => (
          <label key={p.name}>{p.label}
            <input inputMode="decimal" value={draft[p.name] ?? ""} placeholder={current[p.name] == null ? "not set" : `now ${shown(current[p.name], p.unit)}`}
              onChange={(e) => setDraft({ ...draft, [p.name]: e.target.value })} />
          </label>
        ))}
        <button className="btn primary">Recalculate</button>
      </form>
      {error && <p className="note error" role="alert">{error}</p>}
      {out && (
        <div className="result-flash" key={JSON.stringify(out.changed)}>
          <p className="big">{total(out.original_total_stroops)} → <b>{total(out.new.estimated_total_stroops)}</b>
            {out.delta_stroops !== null && ` (${out.delta_stroops >= 0 ? "+" : ""}${units(out.delta_stroops)})`}</p>
          <CostBars before={scenario} after={out.new} changedNames={out.changed.map((c) => c.name)} unitsNote={unitsNote} />
          {!!out.no_effect?.length && <p className="note warn">No effect on this plan: {out.no_effect.map((n) => cap(label(n))).join(", ")}. {out.no_effect.length === 1 ? "That input does" : "Those inputs do"} not enter the cost of this scenario, so the total did not move.</p>}
          <ul className="list">
            {out.changed.map((c) => { const u = PARAMS.find((p) => p.name === c.name)?.unit ?? "plain"; return <li key={c.name}>{cap(label(c.name))}: {shown(c.before, u)} → {shown(c.after, u)}</li>; })}
            {out.notes.map((n) => <li key={n}>{plain(n)}</li>)}
          </ul>
          <p className="hint">The saved analysis is unchanged.</p>
        </div>
      )}
    </>
  );
}
