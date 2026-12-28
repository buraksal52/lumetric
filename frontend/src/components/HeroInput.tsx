import type { FormEvent } from "react";
import type { AnalysisFormState } from "./useAnalysisForm";

export function HeroInput({ form }: { form: AnalysisFormState }) {
  const { values, errors, failure, busy, isExample } = form;
  function submit(e: FormEvent) {
    e.preventDefault();
    form.submit("hero").then((found) => {
      // Errors on the address stay here; anything else is fixed in the form below.
      const other = Object.keys(found).find((k) => k !== "target");
      if (!found.target && other) requestAnimationFrame(() => document.getElementById(`f-${other}`)?.focus());
      else if (found.target) document.getElementById("hero-address")?.focus();
    });
  }
  return (
    <form className="hero-input" onSubmit={submit} noValidate>
      <div className="label-row">
        <label htmlFor="hero-address">Stellar address</label>
        <span className="pill">{values.network === "testnet" ? "Testnet" : "Public network"}</span>
      </div>
      <div className="input-row">
        <input
          id="hero-address" className="mono" placeholder="G..." spellCheck={false} autoComplete="off" value={values.target}
          onChange={(e) => form.set({ target: e.target.value })}
          aria-invalid={!!errors.target} aria-describedby={errors.target ? "hero-error" : undefined}
        />
        <button className="btn primary" disabled={busy} aria-busy={busy}>
          {busy ? <><i className="spinner" aria-hidden="true" /> Analyzing…</> : "Analyze"}
        </button>
      </div>
      {errors.target && <p id="hero-error" className="field-error" role="alert"><b aria-hidden="true">!</b> {errors.target}</p>}
      {failure?.from === "hero" && <p className="field-error" role="alert"><b aria-hidden="true">!</b> The analysis did not start. {failure.message}</p>}
      <button type="button" className="textlink" onClick={form.fillExample}>Try an example address</button>
      <p className="help" role="status">{isExample ? "Example filled in: its dates and example assumptions are set below. Press Analyze." : ""}</p>
    </form>
  );
}
