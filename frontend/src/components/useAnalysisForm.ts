import { useRef, useState } from "react";
import { api, type RequestBody } from "../api/client";
import { EXAMPLE } from "../example";
import { addressError, toStroops } from "../format";

const inputTime = (d: Date) => d.toISOString().slice(0, 16);
function rangeOf(days: number) {
  const end = new Date();
  end.setUTCSeconds(0, 0);
  return { range: days as number | null, end: inputTime(end), start: inputTime(new Date(end.getTime() - days * 86_400_000)) };
}

const blank = () => ({
  network: "testnet", target: "", assetKind: "native", code: "", issuer: "", ...rangeOf(7),
  lockDays: "", baseFee: "", ratePct: "", other: "", external: "", acquisition: "", trustlines: "", consolidate: true, useNetwork: false,
  conversion: "", conversionSource: "",
});
export type Values = ReturnType<typeof blank>;
export type FieldName = keyof Values;
export type Errors = Partial<Record<FieldName, string>>;
export const ASSUMPTION_FIELDS: FieldName[] = ["lockDays", "baseFee", "ratePct", "other", "external", "acquisition", "trustlines", "conversion"];

/** "5" (percent) -> "0.05" (fraction) without floating point. */
function fraction(pct: string): string {
  const [w, f = ""] = pct.trim().split(".");
  const digits = w.padStart(3, "0") + f;
  const at = digits.length - f.length - 2;
  return `${digits.slice(0, at)}.${digits.slice(at)}`.replace(/^0+(?=\d)/, "");
}

function validate(f: Values): { errors: Errors; body: RequestBody } {
  const errors: Errors = {};
  const issued = f.assetKind === "issued";
  const scenario: Record<string, unknown> = { consolidate_at_end: f.consolidate };
  const costs: Record<string, unknown> = {};

  const address = addressError(f.target);
  if (address) errors.target = address;
  if (!f.start) errors.start = "Choose a complete start date and time.";
  if (!f.end) errors.end = "Choose a complete end date and time.";
  if (f.start && f.end && f.start >= f.end) errors.end = "The end must be after the start.";

  const number = (name: FieldName, pattern: RegExp, message: string) => {
    const v = String(f[name]).trim();
    if (!v) return null;
    if (!pattern.test(v)) { errors[name] = message; return null; }
    return v;
  };
  const whole = (name: FieldName) => number(name, /^\d+$/, "Enter a whole number.");
  const decimal = (name: FieldName) => number(name, /^\d+(\.\d+)?$/, "Enter a number such as 7 or 2.5.");
  const xlm = (name: FieldName) => {
    const v = String(f[name]).trim();
    if (!v) return null;
    const s = toStroops(v);
    if (s === null) errors[name] = "Enter an XLM amount with at most 7 decimals.";
    return s;
  };

  const lockDays = decimal("lockDays"), baseFee = whole("baseFee"), rate = decimal("ratePct");
  const other = xlm("other"), external = xlm("external"), acquisition = xlm("acquisition");
  if (lockDays) scenario.lock_days = lockDays;
  if (baseFee) costs.base_fee_stroops_per_operation = Number(baseFee);
  if (rate) costs.annual_opportunity_rate = fraction(rate);
  if (other !== null) costs.other_nonrecoverable_stroops = Number(other);
  if (external !== null) costs.external_service_stroops = Number(external);
  if (acquisition !== null) costs.account_acquisition_stroops_per_account = Number(acquisition);

  const code = f.code.trim();
  if (issued) {
    if (!/^[A-Za-z0-9]{1,12}$/.test(code)) errors.code = "Enter the asset code, 1 to 12 letters or digits.";
    const issuer = addressError(f.issuer);
    if (issuer) errors.issuer = issuer;
    const trustlines = whole("trustlines"), conversion = decimal("conversion");
    if (trustlines) scenario.payers_needing_trustline = Number(trustlines);
    if (conversion) costs.conversion = {
      xlm_per_asset_unit: conversion, origin: "manual", source: f.conversionSource.trim() || null, as_of: new Date().toISOString(),
    };
  }
  return {
    errors,
    body: {
      network: f.network as RequestBody["network"], target: f.target.trim(), start: `${f.start}:00Z`, end: `${f.end}:00Z`,
      asset: issued ? { type: code.length <= 4 ? "credit_alphanum4" : "credit_alphanum12", code, issuer: f.issuer.trim() } : { type: "native" },
      scenario, costs, ...(f.useNetwork ? { use_network_parameters: true } : {}),
    },
  };
}

export type Origin = "hero" | "form";

export function useAnalysisForm() {
  const [values, setValues] = useState(blank);
  const [errors, setErrors] = useState<Errors>({});
  const [failure, setFailure] = useState<{ from: Origin; message: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [isExample, setIsExample] = useState(false);
  const inFlight = useRef(false);
  // same request -> same key, never a duplicate
  const sent = useRef({ body: "", key: "" });

  function set(patch: Partial<Values>) {
    setFailure(null);
    setErrors((e) => {
      const next = { ...e };
      for (const k of Object.keys(patch) as FieldName[]) delete next[k];
      return next;
    });
    setValues((v) => {
      const next = { ...v, ...patch };
      // Leaving the example address: drop the example's own dates and assumptions, keep anything edited since.
      if (isExample && patch.target !== undefined && patch.target !== EXAMPLE.target) {
        if (v.start === EXAMPLE.start && v.end === EXAMPLE.end) Object.assign(next, rangeOf(7));
        for (const k of ["lockDays", "baseFee", "ratePct"] as const) if (v[k] === EXAMPLE[k]) next[k] = "";
      }
      return next;
    });
    if (patch.target !== undefined && patch.target !== EXAMPLE.target) setIsExample(false);
  }

  function fillExample() {
    const { target, start, end, lockDays, baseFee, ratePct } = EXAMPLE;
    const filled: Values = { ...blank(), target, start, end, range: null, lockDays, baseFee, ratePct };
    setValues(filled);
    setErrors({});
    setFailure(null);
    setIsExample(true);
    return filled;
  }

  /** Returns the field errors (empty when the request was sent). */
  async function submit(from: Origin, filled: Values = values): Promise<Errors> {
    if (inFlight.current) return {};
    // "last N days" means up to now, not up to when the page was opened
    const { errors: found, body } = validate(filled.range ? { ...filled, ...rangeOf(filled.range) } : filled);
    setErrors(found);
    setFailure(null);
    if (Object.keys(found).length) return found;
    inFlight.current = true;
    setBusy(true);
    try {
      const json = JSON.stringify(body);
      if (sent.current.body !== json) sent.current = { body: json, key: crypto.randomUUID() };
      const rec = await api.create(body, sent.current.key);
      const next = `#/analysis/${rec.id}`;
      if (location.hash !== next) {
        const moved = new Promise((done) => window.addEventListener("hashchange", done, { once: true }));
        location.hash = next;
        await moved; // stay "busy" until the page has followed, so the home screen does not flash back
      }
    } catch (err) {
      const message = (err as Error).message;
      if (message.includes("not a valid Stellar")) {
        const mistyped = { target: "That address is mistyped: its checksum does not match. Copy it again." };
        setErrors(mistyped);
        return mistyped;
      }
      setFailure({ from, message });
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
    return {};
  }

  return { values, errors, failure, busy, isExample, set, submit, fillExample, pickRange: (d: number) => set(rangeOf(d)) };
}
export type AnalysisFormState = ReturnType<typeof useAnalysisForm>;
