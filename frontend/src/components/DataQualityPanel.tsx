import type { Result } from "../api/client";
import { words } from "../format";

export function DataQualityPanel({ result }: { result: Result }) {
  const q = result.data_quality;
  const sc = result.scenario;
  const excluded = Object.entries(result.observations?.excluded ?? {}).filter(([, n]) => n > 0);
  const missing = [
    ...(q?.partial_reasons ?? []),
    ...(result.incomplete_reasons ?? []).filter((r) => !q?.partial_reasons.includes(r)),
    ...(q?.unknown_fields ?? []).map((f) => `unknown field: ${f}`),
    ...(q?.unsupported ?? []).map((f) => `unsupported, not counted: ${f}`),
  ];
  return (
    <div className="three">
      <div className="box observed">
        <h4>Measured</h4>
        {q ? <ul className="list">
          <li>Coverage: <span className={`badge ${q.coverage}`}>{q.coverage}</span></li>
          <li>{q.records_seen.toLocaleString("en-US")} records over {q.pages_fetched} page(s)</li>
          {result.source && <li className="break">Source: {result.source.base_url}</li>}
          {excluded.map(([k, n]) => <li key={k}>{n} excluded: {words(k)}</li>)}
          {!!result.observations?.duplicates_dropped && <li>{result.observations.duplicates_dropped} duplicates dropped</li>}
        </ul> : <p>Nothing was measured.</p>}
      </div>
      <div className="box assumed">
        <h4>Assumed</h4>
        {sc ? <ul className="list">{sc.assumptions.map((a) => <li key={a.name}>{a.statement}</li>)}</ul> : <p>No scenario was evaluated.</p>}
      </div>
      <div className="box missing">
        <h4>Missing or unsupported</h4>
        {missing.length ? <ul className="list">{missing.map((m) => <li key={m}>{m}</li>)}</ul> : <p>Nothing was reported missing. That does not make the data complete beyond the stated source.</p>}
      </div>
    </div>
  );
}
