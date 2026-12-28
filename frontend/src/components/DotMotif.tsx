import { useState, type CSSProperties } from "react";

// Illustration only. Fixed seed: irregular, but the same on every render.
let seed = 11;
const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
const organic = Array.from({ length: 40 }, () => ({ x: 8 + random() * 190, y: 8 + random() * 54, r: 2 + random() * 2.6 }));
const grid = organic.map((_, i) => ({ x: 318 + (i % 10) * 20, y: 11 + Math.floor(i / 10) * 16 }));
// pair dots left-to-right so their paths do not cross much
const from = [...organic].sort((a, b) => a.x - b.x);
const to = [...grid].sort((a, b) => a.x - b.x || a.y - b.y);

export function DotMotif() {
  const [run, setRun] = useState(0);
  return (
    <figure className="motif">
      <svg viewBox="0 0 510 70" role="img" aria-label="Illustration: scattered organic payments, and the same number of payments arranged in a strict grid to imitate them.">
        <g className="organic">{organic.map((d, i) => <circle key={i} cx={d.x} cy={d.y} r={d.r} />)}</g>
        <path className="arrow" d="M232 35h52m-8-7 8 7-8 7" />
        <g key={run} className="imitated">
          {to.map((d, i) => <circle key={i} cx={d.x} cy={d.y} r="3.4" style={{ "--dx": `${from[i].x - d.x}px`, "--dy": `${from[i].y - d.y}px` } as CSSProperties} />)}
        </g>
      </svg>
      <figcaption>
        <span className="swatch observed">Organic payments</span>
        <span className="swatch imitated">Imitated payments</span>
        <span className="help">Illustration, not data</span>
        <button type="button" className="textlink replay" onClick={() => setRun((n) => n + 1)}>Replay</button>
      </figcaption>
    </figure>
  );
}
