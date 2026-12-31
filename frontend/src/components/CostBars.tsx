import type { Scenario } from "../api/client";
import { label } from "../copy";
import { units } from "../format";

const cap = (s: string) => s[0].toUpperCase() + s.slice(1);
type Comp = Scenario["costs"]["components"][number];

/**
 * Two stacked bars on one scale: the saved estimate and the what-if. Each segment is one cost component with a known amount.
 * A component without an amount (an input is missing) has no segment and is listed as unknown, never drawn as zero.
 * The table under the bars carries the same numbers as text.
 */
export function CostBars({ before, after, changedNames, unitsNote }: { before: Scenario; after: Scenario; changedNames: string[]; unitsNote: string }) {
  const names = [...new Set([...before.costs.components, ...after.costs.components].map((c) => c.name))];
  const find = (s: Scenario, n: string): Comp | undefined => s.costs.components.find((c) => c.name === n);
  const total = (s: Scenario) => s.costs.components.reduce((a, c) => a + (c.amount_stroops ?? 0), 0);
  const scale = Math.max(total(before), total(after), 1);
  const row = (title: string, s: Scenario, total_: number | null) => (
    <div className="costbar-row">
      <span className="costbar-name">{title}</span>
      <div className="costbar" role="img" aria-label={`${title}: ${total_ === null ? "no total" : units(total_) + " XLM"}`}>
        {names.map((n, i) => {
          const c = find(s, n), v = c?.amount_stroops ?? 0;
          return v > 0 ? <span key={n} className={`seg s${i % 6}`} style={{ width: `${(v / scale) * 100}%` }} title={`${cap(label(n))}: ${units(v)} XLM`} /> : null;
        })}
      </div>
      <span className="costbar-total">{total_ === null ? "no total" : `${units(total_)} XLM`}</span>
    </div>
  );
  return (
    <div className="costlab">
      {row("Saved", before, before.estimated_total_stroops)}
      {row("What if", after, after.estimated_total_stroops)}
      <table className="costbar-table">
        <thead><tr><th scope="col">Component</th><th scope="col" className="r">Saved</th><th scope="col" className="r">What if</th></tr></thead>
        <tbody>
          {names.map((n, i) => {
            const a = find(before, n)?.amount_stroops ?? null, b = find(after, n)?.amount_stroops ?? null;
            const omitted = (s_: Scenario) => { const c = find(s_, n); return !!c && c.basis === "assumed" && c.name !== "capital_opportunity_cost" && c.amount_stroops === 0; };
            const text = (v: number | null, s_: Scenario) => (omitted(s_) ? "not included" : v === null ? "unknown" : `${units(v)} XLM`);
            return (
              <tr key={n} className={a !== b ? "changed" : ""}>
                <th scope="row"><span className={`dot s${i % 6}`} aria-hidden="true" />{cap(label(n))}{a !== b && <span className="hint"> changed</span>}</th>
                <td className="r">{text(a, before)}</td><td className="r">{text(b, after)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="hint">Changed input: {changedNames.length ? changedNames.map((n) => cap(label(n))).join(", ") : "none"}. Everything else is as saved. {unitsNote}</p>
    </div>
  );
}
