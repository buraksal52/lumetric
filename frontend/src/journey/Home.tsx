import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { AnalysisForm } from "../components/AnalysisForm";
import type { AnalysisFormState } from "../components/useAnalysisForm";

const BAD = "That is not a Stellar address. It starts with G and has 56 characters.";

/** The first screen: headline, one address field, the example. Other options sit behind "Change". */
export function Home({ form, notice, onSubmit, onExample }: {
  form: AnalysisFormState; notice: ReactNode; onSubmit: () => void; onExample: () => void;
}) {
  const { values: f, errors, failure, busy } = form;
  const [options, setOptions] = useState(false);
  const [shake, setShake] = useState(0);
  const other = Object.keys(errors).some((k) => k !== "target");
  useEffect(() => { if (other || failure?.from === "form") setOptions(true); }, [other, failure]);
  const error = !errors.target ? null
    : !f.target.trim() ? "Paste an address first, or try the example."
      : errors.target.includes("checksum") ? errors.target : BAD;

  function submit(e: FormEvent) {
    e.preventDefault();
    setShake((n) => n + 1);
    onSubmit();
  }

  const days = f.range === 1 ? "24 hours" : `${f.range} days`;
  const network = f.network === "public" ? "the public network (Mainnet), read only" : "Testnet";
  const looks = f.range ? `Looks at the last ${days} on ${network}` : `Looks at ${f.start.replace("T", " ")} to ${f.end.replace("T", " ")} UTC on ${network}`;

  return (
    <section className="chap" aria-labelledby="home-title">
      <h1 id="home-title">How much would it cost to fake that volume?</h1>
      <p className="lead">Paste a Stellar address. See its payments, then what it would cost to reproduce them.</p>
      <form className={`go ${error && shake ? `bad shake${shake % 2}` : ""}`} onSubmit={submit} noValidate>
        <label className="vh" htmlFor="addr">Stellar address</label>
        <input id="addr" placeholder="G…" spellCheck={false} autoComplete="off" value={f.target}
          aria-invalid={!!error} aria-describedby={error ? "addr-error" : undefined} onChange={(e) => form.set({ target: e.target.value })} />
        <button className="btn" disabled={busy}>Analyze</button>
      </form>
      {error && <p className="err" id="addr-error" role="alert">{error}</p>}
      {failure?.from === "hero" && (
        <p className="err" role="alert">The analysis did not start. {failure.message} <button type="button" className="link" onClick={onSubmit}>Try again</button></p>
      )}
      {notice}
      <button type="button" className="link" onClick={onExample}>Try an example address</button>
      <p className="small">{looks}{f.assetKind === "issued" ? `, asset ${f.code || "to be entered"}` : ""}. <button type="button" className="link" aria-expanded={options} aria-controls="options" onClick={() => setOptions(!options)}>Change</button></p>
      <div id="options" className="options" hidden={!options}><AnalysisForm form={form} /></div>
    </section>
  );
}
