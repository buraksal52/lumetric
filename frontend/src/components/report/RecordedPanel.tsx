import { api } from "../../api/client";
import { stamp } from "../../format";
import { Loading, Section, useLoad } from "./ui";

export const isRecorded = (label: string | null | undefined) => !!label && label.startsWith("RECORDED DEMO DATA");

/** Shown for analyses loaded from a recording: which evidence file is the original, which is derived, and why the hashes differ. */
export function RecordedPanel({ id }: { id: string }) {
  const { data, error } = useLoad(() => api.recorded(id), id);
  if (!data) return <Section id="recorded" title="Recorded data"><Loading error={error} what="the recording" /></Section>;
  if (!data.is_recorded || !data.original || !data.derived) return null;
  const o = data.original, d = data.derived;
  return (
    <Section id="recorded" title="Recorded data, not collected live">
      <p className="note warn">This analysis was loaded from a recording ({data.source_file}) on {stamp(data.loaded_at ?? "")} without contacting the network. What you see was collected on {o.created_at ? stamp(o.created_at) : "an earlier day"}, not now.</p>
      <p>{data.statement}</p>
      <div className="twocol">
        <div>
          <h3>Original evidence</h3>
          <p className="mono break">{o.hash}</p>
          <p className="hint">Version {o.evidence_version}. {o.note} Matches its own content now: <b>{o.verified_now ? "yes" : "no"}</b>.</p>
          <p><a href={`/api/analyses/${id}/recorded/original-evidence`} target="_blank" rel="noreferrer">Open the original file</a></p>
        </div>
        <div>
          <h3>Derived evidence (this page)</h3>
          <p className="mono break">{d.hash}</p>
          <p className="hint">Version {d.evidence_version}. {d.note}</p>
        </div>
      </div>
      <p><b>The hashes {data.hashes_equal ? "are equal" : "differ"}.</b>{!data.hashes_equal && " Why:"}</p>
      {!data.hashes_equal && <ul className="list">{data.why_different?.map((w) => <li key={w}>{w}</li>)}</ul>}
    </Section>
  );
}
