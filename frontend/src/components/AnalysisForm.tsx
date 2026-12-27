import { useState, type FormEvent } from "react";
import { api, type RequestBody } from "../api/client";
import { toStroops } from "../format";

const EMPTY = {
  network: "testnet", target: "", start: "", end: "", assetKind: "native", code: "", issuer: "",
  lockDays: "", baseFee: "", ratePct: "", other: "", external: "", trustlines: "", consolidate: true,
  conversion: "", conversionSource: "",
};

const inputTime = (d: Date) => d.toISOString().slice(0, 16);

/** "5" (percent) -> "0.05" (fraction) without floating point. */
function fraction(pct: string): string {
  const [w, f = ""] = pct.trim().split(".");
  const digits = w.padStart(3, "0") + f;
  const at = digits.length - f.length - 2;
  return `${digits.slice(0, at)}.${digits.slice(at)}`.replace(/^0+(?=\d)/, "");
}

export function AnalysisForm() {
  const [f, setF] = useState(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [key, setKey] = useState(() => crypto.randomUUID()); // same form state -> same request, never a duplicate

  const set = (patch: Partial<typeof EMPTY>) => { setF((p) => ({ ...p, ...patch })); setKey(crypto.randomUUID()); setError(""); };
  const field = (name: keyof typeof EMPTY) => ({
    value: f[name] as string,
    onChange: (e: { target: { value: string } }) => set({ [name]: e.target.value }),
  });
  const lastDays = (n: number) => {
    const end = new Date();
    end.setUTCSeconds(0, 0);
    set({ end: inputTime(end), start: inputTime(new Date(end.getTime() - n * 86_400_000)) });
  };
  const issued = f.assetKind === "issued";

  function body(): RequestBody {
    if (!/^G[A-Z2-7]{55}$/.test(f.target.trim())) throw new Error("The address must be a 56-character Stellar account starting with G.");
    if (!f.start || !f.end) throw new Error("Choose a start and an end, or use one of the shortcuts.");
    if (f.start >= f.end) throw new Error("The start must be before the end.");
    const scenario: Record<string, unknown> = { consolidate_at_end: f.consolidate };
    const costs: Record<string, unknown> = {};
    const whole = (v: string, label: string) => {
      if (!/^\d+$/.test(v.trim())) throw new Error(`${label} must be a whole number.`);
      return Number(v);
    };
    const decimal = (v: string, label: string) => {
      if (!/^\d+(\.\d+)?$/.test(v.trim())) throw new Error(`${label} must be a positive number.`);
      return v.trim();
    };
    const xlm = (v: string, label: string) => {
      const s = toStroops(v);
      if (s === null) throw new Error(`${label} must be an XLM amount with at most 7 decimals.`);
      return Number(s);
    };
    if (f.lockDays) scenario.lock_days = decimal(f.lockDays, "Lock duration");
    if (f.baseFee) costs.base_fee_stroops_per_operation = whole(f.baseFee, "Base fee");
    if (f.ratePct) costs.annual_opportunity_rate = fraction(decimal(f.ratePct, "Annual rate"));
    if (f.other) costs.other_nonrecoverable_stroops = xlm(f.other, "Other expenditure");
    if (f.external) costs.external_service_stroops = xlm(f.external, "External service cost");
    if (issued) {
      if (f.trustlines) scenario.payers_needing_trustline = whole(f.trustlines, "Payers needing a trustline");
      if (f.conversion) costs.conversion = {
        xlm_per_asset_unit: decimal(f.conversion, "Conversion rate"), origin: "manual",
        source: f.conversionSource.trim() || null, as_of: new Date().toISOString(),
      };
    }
    const code = f.code.trim();
    return {
      network: f.network as RequestBody["network"], target: f.target.trim(),
      start: `${f.start}:00Z`, end: `${f.end}:00Z`,
      asset: issued ? { type: code.length <= 4 ? "credit_alphanum4" : "credit_alphanum12", code, issuer: f.issuer.trim() } : { type: "native" },
      scenario, costs,
    };
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const rec = await api.create(body(), key);
      location.hash = `#/analysis/${rec.id}`;
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const missing = [!f.lockDays && "lock duration", !f.baseFee && "base fee", !f.ratePct && "annual rate",
    issued && !f.trustlines && "trustline count", issued && !f.conversion && "XLM conversion rate"].filter(Boolean);

  return (
    <form className="panel form" onSubmit={submit} noValidate>
      <fieldset>
        <legend><span className="num">1</span> What to look at</legend>
        <label className="wide">Target address
          <input {...field("target")} placeholder="G…" spellCheck={false} autoComplete="off" className="mono" />
        </label>
        <label>Network
          <select {...field("network")}><option value="testnet">Testnet</option><option value="public">Public (Mainnet, not verified)</option></select>
        </label>
        <label>Asset
          <select {...field("assetKind")}><option value="native">XLM (native)</option><option value="issued">Issued asset</option></select>
        </label>
        {issued && <>
          <label>Asset code<input {...field("code")} maxLength={12} placeholder="USDC" /></label>
          <label className="wide">Issuer address<input {...field("issuer")} className="mono" placeholder="G…" spellCheck={false} /></label>
        </>}
        <label>From (UTC)<input type="datetime-local" {...field("start")} /></label>
        <label>Until (UTC, excluded)<input type="datetime-local" {...field("end")} /></label>
        <div className="wide chips">
          {[1, 7, 30, 90].map((n) => <button type="button" key={n} className="chip" onClick={() => lastDays(n)}>Last {n === 1 ? "24 hours" : `${n} days`}</button>)}
        </div>
      </fieldset>

      <fieldset>
        <legend><span className="num">2</span> Scenario assumptions</legend>
        <div className="wide chips">
          <button type="button" className="chip solid" onClick={() => set({ lockDays: "7", baseFee: "100", ratePct: "5" })}>Fill example values</button>
          <span className="hint">Examples only: 7 days, 100 stroops, 5% a year. Check them before relying on the result.</span>
        </div>
        <label>Funds locked for (days)<input {...field("lockDays")} inputMode="decimal" /></label>
        <label>Fee per operation (stroops)<input {...field("baseFee")} inputMode="numeric" /></label>
        <label>Annual opportunity rate (%)<input {...field("ratePct")} inputMode="decimal" /></label>
        {issued && <>
          <label>Payers needing a trustline<input {...field("trustlines")} inputMode="numeric" /></label>
          <label>XLM per 1 {f.code || "unit"} (manual)<input {...field("conversion")} inputMode="decimal" /></label>
          <label>Where the rate came from<input {...field("conversionSource")} /></label>
        </>}
        <details className="wide">
          <summary>More options</summary>
          <div className="grid">
            <label>Other expenditure (XLM)<input {...field("other")} inputMode="decimal" placeholder="assumed 0" /></label>
            <label>External services / accounts (XLM)<input {...field("external")} inputMode="decimal" placeholder="assumed 0" /></label>
            <label className="check"><input type="checkbox" checked={f.consolidate} onChange={(e) => set({ consolidate: e.target.checked })} /> Sweep funds back at the end</label>
          </div>
        </details>
      </fieldset>

      {missing.length > 0 && <p className="note warn">Without {missing.join(", ")} you will still see the observations, but no cost total. Missing values are never guessed.</p>}
      {error && <p className="note error" role="alert">{error}</p>}
      <button className="btn mint" disabled={busy}>{busy ? "Starting…" : "Run analysis"} <span aria-hidden>»</span></button>
    </form>
  );
}
