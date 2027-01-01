import type { Analysis } from "../api/client.ts";
import { label, plain } from "../copy.ts";

/** What is incomplete about this result, in words; empty when nothing is. */
export function missingItems(rec: Analysis): string[] {
  const q = rec.result?.data_quality, sc = rec.result?.scenario;
  const out: string[] = [];
  if (rec.status === "failed") out.push(`The analysis failed: ${plain(rec.error ?? "no reason recorded")}. No results are shown as if they were real.`);
  else {
    if ((q && q.coverage !== "complete") || (rec.status === "partial" && !sc?.missing_inputs.length))
      out.push(`Not all payments were collected: ${plain(q?.partial_reasons.join("; ") || rec.error || "no reason recorded")}.`);
    if (sc && sc.missing_inputs.length) out.push(`No cost total without: ${sc.missing_inputs.map(label).join(", ")}.`);
  }
  return out;
}
