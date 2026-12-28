import { useState, type FormEvent } from "react";
import { addressError } from "../format";

export function HeroInput({ value, onChange, onSubmit, onExample }: {
  value: string; onChange: (v: string) => void; onSubmit: () => void; onExample: () => void;
}) {
  const [error, setError] = useState("");
  function submit(e: FormEvent) {
    e.preventDefault();
    const problem = addressError(value);
    setError(problem);
    if (!problem) onSubmit();
  }
  return (
    <form className="hero-input" onSubmit={submit} noValidate>
      <div className="label-row">
        <label htmlFor="hero-address">Stellar address</label>
        <span className="testnet">Testnet</span>
      </div>
      <div className="input-row">
        <input
          id="hero-address" className="mono" placeholder="G..." spellCheck={false} autoComplete="off" value={value}
          onChange={(e) => { onChange(e.target.value); setError(""); }}
          aria-invalid={!!error} aria-describedby={error ? "hero-error" : undefined}
        />
        <button className="btn mint">Analyze</button>
      </div>
      {error && <p id="hero-error" className="field-error" role="alert"><b aria-hidden="true">!</b> {error}</p>}
      <button type="button" className="textlink" onClick={() => { setError(""); onExample(); }}>Try an example address</button>
    </form>
  );
}
