import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { ASSUMPTION_FIELDS, type AnalysisFormState, type FieldName } from "./useAnalysisForm";

export function AnalysisForm({ form }: { form: AnalysisFormState }) {
  const { values: f, errors, failure, busy, set } = form;
  const [open, setOpen] = useState(false);
  const issued = f.assetKind === "issued";
  const assumptionError = ASSUMPTION_FIELDS.some((n) => errors[n]);
  useEffect(() => { if (assumptionError) setOpen(true); }, [assumptionError, errors]);

  const describe = (name: FieldName, help?: string) => ({
    id: `f-${name}`,
    "aria-invalid": !!errors[name],
    "aria-describedby": [help && `h-${name}`, errors[name] && `e-${name}`].filter(Boolean).join(" ") || undefined,
  });
  const input = (name: FieldName, extra: Record<string, unknown> = {}, help?: string) => (
    <input {...describe(name, help)} value={f[name] as string} onChange={(e) => set({ [name]: e.target.value })} {...extra} />
  );
  const dateInput = (name: "start" | "end") => (
    <input type="datetime-local" {...describe(name)} value={f[name]} onChange={(e) => set({ [name]: e.target.value, range: null })} />
  );
  const field = (name: FieldName, label: string, control: ReactNode, help?: string, wide = false) => (
    <div className={`field ${wide ? "wide" : ""}`}>
      <label htmlFor={`f-${name}`}>{label}</label>
      {control}
      {help && <p className="help" id={`h-${name}`}>{help}</p>}
      {errors[name] && <p className="field-error" id={`e-${name}`}><b aria-hidden="true">!</b> {errors[name]}</p>}
    </div>
  );

  function submit(e: FormEvent) {
    e.preventDefault();
    form.submit("form").then((found) => {
      const first = Object.keys(found)[0];
      if (first) requestAnimationFrame(() => document.getElementById(`f-${first}`)?.focus());
    });
  }

  return (
    <form className="panel form" onSubmit={submit} noValidate>
      <div className="fields">
        {field("target", "Stellar address", input("target", { className: "mono", placeholder: "G...", spellCheck: false, autoComplete: "off" }), undefined, true)}
        {field("network", "Network", (
          <select {...describe("network")} value={f.network} onChange={(e) => set({ network: e.target.value })}>
            <option value="testnet">Testnet</option><option value="public">Public (Mainnet, read-only)</option>
          </select>
        ))}
        {field("assetKind", "Asset", (
          <select {...describe("assetKind")} value={f.assetKind} onChange={(e) => set({ assetKind: e.target.value })}>
            <option value="native">XLM (native)</option><option value="issued">Issued asset</option>
          </select>
        ))}
        {issued && <>
          {field("code", "Asset code", input("code", { maxLength: 12, placeholder: "USDC" }))}
          {field("issuer", "Issuer address", input("issuer", { className: "mono", placeholder: "G...", spellCheck: false }), undefined, true)}
        </>}
        <div className="wide chips" role="group" aria-label="Time range shortcuts">
          {[1, 7, 30, 90].map((n) => (
            <button type="button" key={n} className="chip" aria-pressed={f.range === n} onClick={() => form.pickRange(n)}>Last {n === 1 ? "24 hours" : `${n} days`}</button>
          ))}
        </div>
        {field("start", "From (UTC)", dateInput("start"))}
        {field("end", "Until (UTC, excluded)", dateInput("end"))}
      </div>

      <div className={`optional ${open ? "open" : ""}`}>
        <button type="button" className="disclosure" aria-expanded={open} aria-controls="assumptions" onClick={() => setOpen(!open)}>
          <span className="chevron" aria-hidden="true" /> Scenario assumptions <span className="pill">Optional</span>
        </button>
        <p className="help">Left empty, the result shows what was observed but no cost estimate.</p>
        <div id="assumptions" className="fields disclosed" hidden={!open}>
          <div className="wide example-fill">
            <button type="button" className="btn secondary" onClick={() => set({ lockDays: "7", baseFee: "100", ratePct: "5" })}>Fill example values</button>
            <span className="help">Examples only: 7 days, 100 stroops, 5% a year. Check them before relying on the result.</span>
          </div>
          {field("lockDays", "Funds locked for (days)", input("lockDays", { inputMode: "decimal" }))}
          {field("baseFee", "Fee per operation (stroops)", input("baseFee", { inputMode: "numeric" }, "help"), "A stroop is 0.0000001 XLM. 100 is the network minimum fee.")}
          {field("ratePct", "Annual opportunity rate (%)", input("ratePct", { inputMode: "decimal" }, "help"), "What the locked money could have earned elsewhere in a year.")}
          {issued && <>
            {field("trustlines", "Payers needing a trustline", input("trustlines", { inputMode: "numeric" }))}
            {field("conversion", `XLM per 1 ${f.code || "unit"} (manual)`, input("conversion", { inputMode: "decimal" }))}
            {field("conversionSource", "Where the rate came from", input("conversionSource"))}
          </>}
          {field("other", "Other expenditure (XLM)", input("other", { inputMode: "decimal", placeholder: "assumed 0" }))}
          {field("acquisition", "Cost of obtaining one payer account (XLM)", input("acquisition", { inputMode: "decimal", placeholder: "assumed 0" }, "help"), "Multiplied by the number of payer accounts the plan must control. Your own figure, not market data.")}
          {field("external", "Other external services (XLM)", input("external", { inputMode: "decimal", placeholder: "assumed 0" }))}
          <label className="check"><input type="checkbox" checked={f.useNetwork} onChange={(e) => set({ useNetwork: e.target.checked })} /> Use the network's current base fee (read from Horizon when the fee field is empty)</label>
          <label className="check"><input type="checkbox" checked={f.consolidate} onChange={(e) => set({ consolidate: e.target.checked })} /> Sweep funds back at the end</label>
        </div>
      </div>

      {failure?.from === "form" && <p className="note error" role="alert"><b>The analysis did not start.</b> {failure.message}</p>}
      <button id="run" className="btn primary" disabled={busy} aria-busy={busy}>
        {busy ? <><i className="spinner" aria-hidden="true" /> Analyzing…</> : <>Run analysis <span aria-hidden>»</span></>}
      </button>
    </form>
  );
}
