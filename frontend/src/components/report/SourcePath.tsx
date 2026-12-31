import type { SourceRefs } from "../../api/client";
import { short } from "../../format";
import { Fold } from "./ui";

const FIELD: [RegExp, string][] = [
  [/^observations\.operations/, "the stored payments (amount, time, sender, transaction)"],
  [/^observations\.activity/, "the counted totals (payments, payers, volume, days)"],
  [/^relationships\.edges/, "the list of payer addresses and what each sent"],
  [/^relationships\.funder/, "who created the payer accounts"],
  [/^relationships\.fee_payers/, "who paid the network fee of each looked-up transaction"],
  [/^outgoing/, "payments the target sent"],
];
const describeField = (e: string) => FIELD.find(([re]) => re.test(e))?.[1] ?? e;
const name = (kind: string, id: string) => (kind === "operation" ? `payment ${short(id)}` : `creation of ${short(id)}`);

function Sources({ refs }: { refs: SourceRefs | null }) {
  if (!refs || refs.basis === "none") {
    return <p>No source list is attached to this check. {refs?.note ?? "Which stored records it used is not recorded per item."} The data it used is in the evidence file.</p>;
  }
  if (refs.basis === "all_inputs" || refs.total === 0) return <p>{refs.note}</p>;
  return (
    <>
      <p>Source records: {refs.what} ({refs.total}{refs.total > refs.shown ? `, the first ${refs.shown} are linked` : ""}). These are the records this check was computed from.</p>
      <ul className="list srcs">
        {refs.items.map((i) => (
          <li key={i.id} className="mono break">
            {i.url ? <a href={i.url} target="_blank" rel="noreferrer">{name(i.kind, i.id)}</a> : <>{name(i.kind, i.id)} (no link stored)</>}
            {i.transaction_hash ? <> · tx {short(i.transaction_hash)}</> : null}
          </li>
        ))}
      </ul>
    </>
  );
}

/** The path from a check back to what it was computed from. Observed, calculated and assumed parts are named separately. */
export function SourcePath({ evidence, rule, title, sentence, refs, partial }: { evidence: string[]; rule: string | null; title: string; sentence: string; refs: SourceRefs | null; partial: boolean }) {
  return (
    <Fold summary="What this rests on" className="srcpath">
      <ol className="path">
        <li><b>Observed.</b> {title}. {sentence}</li>
        <li><b>Data used.</b> {[...new Set(evidence.map(describeField))].join("; ") || "not recorded"}.</li>
        <li><b>Calculated, not observed.</b> {rule ?? "A count or share taken from the stored data."} The thresholds are policy choices, not scientific limits. No assumption about a plan is used here.</li>
        <li><b>Limits.</b> {partial ? "Collection was partial, so this describes only what was collected. " : ""}An address is not necessarily a person, and this is not a verdict.</li>
        <li><b>Sources.</b><Sources refs={refs} /></li>
      </ol>
    </Fold>
  );
}
