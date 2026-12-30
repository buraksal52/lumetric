import { useEffect, useRef, useState, type ReactNode } from "react";
import type { Result } from "../../api/client";
import { count } from "../../copy";
import { short, stamp } from "../../format";
import { groupSmallest, radius } from "../../scale";

/** Draws in once, when first scrolled into view. */
function Drawing({ label, children }: { label: string; children: ReactNode }) {
  const ref = useRef<SVGSVGElement>(null);
  const [state, setState] = useState<"wait" | "play">("wait");
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setState("play"); io.disconnect(); } });
    io.observe(ref.current!);
    return () => io.disconnect();
  }, []);
  return <svg ref={ref} className={`drawing ${state}`} viewBox="0 0 120 48" width="120" height="48" role="img" aria-label={label}>{children}</svg>;
}
const delay = (i: number, n: number) => ({ animationDelay: `${(i / Math.max(n - 1, 1)) * 0.5}s` });

function Timing({ times }: { times: string[] }) {
  const sorted = [...times].sort();
  const ms = sorted.map((t) => Date.parse(t));
  const from = ms[0], span = ms[ms.length - 1] - from;
  const small = ms.length > 40;
  return (
    <Drawing label={`${count(ms.length, "payment")} on a time line from ${stamp(sorted[0])} to ${stamp(sorted[sorted.length - 1])}`}>
      <line x1="4" x2="116" y1="24" y2="24" className="axis-line" />
      {ms.map((t, i) => <circle key={i} className="d" cx={span ? 4 + ((t - from) / span) * 112 : 60} cy={24} r={small ? 1.5 : 3} opacity={small ? 0.55 : 1} style={delay(i, ms.length)} />)}
    </Drawing>
  );
}

function Creator({ funder, payers }: { funder: string; payers: string[] }) {
  const shown = payers.slice(0, 12);
  const rows = Math.min(shown.length, 6), cols = Math.ceil(shown.length / 6);
  const at = (i: number) => ({ x: 6 + Math.floor(i / 6) * 14, y: rows === 1 ? 24 : 5 + (i % 6) * (38 / (rows - 1)) });
  return (
    <Drawing label={`${count(payers.length, "payer account")} created by ${short(funder)}`}>
      {shown.map((p, i) => <line key={p} className="link" x1={at(i).x} y1={at(i).y} x2="100" y2="24" />)}
      {shown.map((p, i) => <circle key={p} className="d" cx={at(i).x} cy={at(i).y} r="3" style={delay(i, shown.length + 1)} />)}
      <circle className="d" cx="100" cy="24" r="7" style={delay(1, 2)} />
      {payers.length > shown.length && <text x={6 + cols * 14 + 4} y="12">+{payers.length - shown.length}</text>}
    </Drawing>
  );
}

function Shares({ volumes }: { volumes: number[] }) {
  const { kept, rest } = groupSmallest(volumes, (v) => v, 8);
  const all = [...kept].sort((a, b) => b - a).concat(rest ? [rest.total] : []);
  const radii = all.map(radius);
  const k = Math.min(22 / Math.max(...radii), (116 - (all.length - 1) * 3) / radii.reduce((s, r) => s + 2 * r, 0));
  let x = 2;
  return (
    <Drawing label={`${count(volumes.length, "payer address", "payer addresses")}, each dot's area showing its share of the volume${rest ? `; the last dot is ${rest.count} smaller ones together` : ""}`}>
      {radii.map((r, i) => { const cx = x + r * k; x = cx + r * k + 3; return <circle key={i} className={`d ${rest && i === radii.length - 1 ? "rest" : ""}`} cx={cx} cy={24} r={r * k} style={delay(i, radii.length)} />; })}
    </Drawing>
  );
}

/** The drawing for one finding, from its own data; findings of other kinds get none. */
export function FindingDrawing({ kind, result }: { kind: string; result: Result }) {
  const ops = result.observations?.operations ?? [];
  const rel = result.relationships;
  if (["payment_regularity", "same_ledger", "day", "time_of_day"].includes(kind) && ops.length) return <Timing times={ops.map((o) => o.created_at)} />;
  if (kind === "creator" && rel) {
    const top = Object.entries(rel.funder_groups).sort((a, b) => b[1] - a[1])[0];
    if (!top) return null;
    return <Creator funder={top[0]} payers={rel.funders.filter((f) => f.funder === top[0]).map((f) => f.account)} />;
  }
  if (kind === "concentration" && rel?.edges.length && !rel.edges_truncated) return <Shares volumes={rel.edges.map((e) => e.volume_stroops)} />;
  return null;
}
