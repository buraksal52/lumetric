// Decorative: the logo's dots, scattered (organic) on the left and on a rigid grid (scripted) on the right.
// Fixed seed: irregular, but the same on every render.
let seed = 11;
const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
const scattered = Array.from({ length: 80 }, () => ({ x: 6 + random() * 460, y: 6 + random() * 58, r: 1.2 + random() * 2.8 }));
const grid = Array.from({ length: 4 }, (_, row) => Array.from({ length: 24 }, (_, col) => ({ x: 560 + col * 19, y: 11 + row * 16 }))).flat();

export function DotMotif() {
  return (
    <svg className="motif" viewBox="0 0 1020 70" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
      <g className="organic">{scattered.map((d, i) => <circle key={i} cx={d.x} cy={d.y} r={d.r} style={{ animationDelay: `${-(i % 11) * 0.7}s` }} />)}</g>
      <g>{grid.map((d, i) => <circle key={i} cx={d.x} cy={d.y} r="2.4" />)}</g>
    </svg>
  );
}
