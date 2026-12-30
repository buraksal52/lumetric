import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { api, type Analysis } from "../../api/client";
import { xlm } from "../../copy";
import { toStroops, units } from "../../format";

export type Scenario = { perAccount: number; total: number };

const phrase = (perAccount: number) => (perAccount === 0 ? "already exist" : `cost ${units(perAccount)} XLM each`);

/**
 * "Assumes the payer accounts [already exist]": the bracket opens a menu. A choice recalculates with the existing
 * what-if endpoint, which stores nothing, so the saved analysis and its evidence file are not changed.
 */
export function Assumption({ rec, scenario, onScenario }: { rec: Analysis; scenario: Scenario | null; onScenario: (s: Scenario | null) => void }) {
  const saved = rec.result?.scenario?.cost_parameters.account_acquisition_stroops_per_account ?? 0;
  const current = scenario?.perAccount ?? saved;
  const [open, setOpen] = useState(false);
  const [custom, setCustom] = useState<string | null>(null);
  const [error, setError] = useState("");
  const box = useRef<HTMLSpanElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const latest = useRef(0);

  useEffect(() => {
    if (!open) return;
    box.current?.querySelector<HTMLButtonElement>("[role=menuitemradio][aria-checked=true], [role=menuitemradio]")?.focus();
    const outside = (e: MouseEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    document.addEventListener("click", outside);
    return () => document.removeEventListener("click", outside);
  }, [open]);

  const close = () => { setOpen(false); setCustom(null); trigger.current?.focus(); };
  async function choose(perAccount: number) {
    close();
    setError("");
    const run = ++latest.current;
    if (perAccount === saved) return onScenario(null);
    try {
      const out = await api.sensitivity(rec.id, { account_acquisition_stroops_per_account: perAccount });
      if (run !== latest.current) return;
      const total = out.new.estimated_total_stroops;
      if (total === null) return setError("That change gives no total.");
      onScenario({ perAccount, total });
    } catch (e) { setError((e as Error).message); }
  }
  function apply(e: FormEvent) {
    e.preventDefault();
    const v = toStroops(custom ?? "");
    if (v === null) return setError("Enter an XLM amount with at most 7 decimals.");
    void choose(Number(v));
  }
  function keys(e: KeyboardEvent) {
    if (e.key === "Escape") return close();
    if (e.key === "Tab") return setOpen(false);
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const items = [...box.current!.querySelectorAll<HTMLButtonElement>("[role=menuitemradio]")];
    const i = items.indexOf(document.activeElement as HTMLButtonElement);
    items[(i + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length].focus();
  }
  const options = [...new Set([0, 10_000_000, 100_000_000, saved])].sort((a, b) => a - b);

  return (
    <>
      <p className="assumption">
        Assumes the payer accounts{" "}
        <span className="live" ref={box} onKeyDown={keys}>
          <button type="button" ref={trigger} className="live-btn" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)}>{phrase(current)}</button>
          {open && (
            <span className="live-menu">
              <span role="menu" aria-label="What the payer accounts cost">
                {options.map((o) => <button key={o} type="button" role="menuitemradio" aria-checked={o === current} tabIndex={-1} onClick={() => choose(o)}>{phrase(o)}</button>)}
                <button type="button" role="menuitemradio" aria-checked={!options.includes(current)} tabIndex={-1} onClick={() => setCustom(custom ?? "")}>custom</button>
              </span>
              {custom !== null && (
                <form onSubmit={apply} noValidate>
                  <label>XLM per payer account<input autoFocus inputMode="decimal" value={custom} onChange={(e) => setCustom(e.target.value)} /></label>
                  <button className="btn primary">Apply</button>
                </form>
              )}
            </span>
          )}
          .
        </span>
      </p>
      {scenario && (
        <p className="yours"><strong>Your scenario.</strong> The saved estimate is {xlm(rec.result!.scenario!.estimated_total_stroops!)} and is unchanged. <button type="button" className="quiet" onClick={() => { latest.current++; setError(""); onScenario(null); }}>Reset</button></p>
      )}
      {error && <p className="note error" role="alert">{error}</p>}
    </>
  );
}
