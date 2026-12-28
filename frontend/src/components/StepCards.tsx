import { useEffect, useRef, useState } from "react";
import { reducedMotion } from "./motion";

type P = [number, number];
type Curve = [P, P, P, P];
const bezier = ([a, b, c, d]: Curve, t: number) => {
  const at = (i: 0 | 1) => (1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * b[i] + 3 * (1 - t) * t * t * c[i] + t ** 3 * d[i];
  return { x: at(0), y: at(1) };
};
const dots = (curve: Curve, n: number) => Array.from({ length: n + 1 }, (_, i) => bezier(curve, i / n));

const inflow: Curve[] = [56, 124, 196, 264].flatMap((x) => [-10, 10].map((o): Curve => [[x + o, 16], [x + o * 3, 90], [160, 100], [160, 164]]));
const quiet = [28, 52, 132, 156];
const observed: Curve[] = [
  [[12, 96], [50, 92], [80, 62], [120, 68]],
  [[120, 68], [165, 74], [180, 126], [225, 112]],
  [[225, 112], [260, 100], [280, 82], [308, 86]],
];
const imitated = observed.map((c) => c.map(([x, y]): P => [x, y + 16]) as Curve);

/** Dots that appear one after another, left to right. */
function Drawn({ curves, className, delay }: { curves: Curve[]; className: string; delay: number }) {
  const all = curves.flatMap((c) => dots(c, 14).slice(1));
  return <g className={`draw ${className}`}>{all.map((p, i) => <circle key={i} cx={p.x} cy={p.y} r="3" style={{ animationDelay: `${delay + (i / all.length) * 850}ms` }} />)}</g>;
}

function Inflow({ delay }: { delay: number }) {
  const ref = useRef<SVGGElement>(null);
  useEffect(() => {
    if (reducedMotion()) return;
    const running = Array.from(ref.current!.children).map((el, i) => {
      const path = dots(inflow[i % inflow.length], 24);
      return el.animate(
        path.map((p, k) => ({ transform: `translate(${p.x}px, ${p.y}px)`, opacity: k === path.length - 1 ? 0 : 1 })),
        { duration: 900, delay: delay + (i % 3) * 90 + Math.floor(i / inflow.length) * 110, easing: "ease-in", fill: "both" },
      );
    });
    return () => running.forEach((a) => a.cancel());
  }, [delay]);
  return <g ref={ref} className="travel">{Array.from({ length: inflow.length * 2 }, (_, i) => <circle key={i} r="4" />)}</g>;
}

const CARDS = [
  { title: "Pick an address", text: "Choose a target, a UTC period and an asset. Payments are read from Horizon; nothing is signed or written on chain." },
  { title: "See what was observed", text: "Volume, payments, payer addresses, daily shape, funders and fee payers. Anything we could not establish is clearly marked." },
  { title: "Price the imitation", text: "One defined plan, its cost and every assumption behind it. You decide what to ask next." },
];

function Art({ index, delay }: { index: number; delay: number }) {
  if (index === 0) return (
    <>
      <g className="rail path">{inflow.flatMap((c, j) => dots(c, 15).map((p, i) => <circle key={`${j}-${i}`} cx={p.x} cy={p.y} r="2" />))}</g>
      <Inflow delay={delay} />
      <circle cx="160" cy="164" r="13" className="ink" />
    </>
  );
  const rails = quiet.map((y) => <g key={y} className="rail">{Array.from({ length: 24 }, (_, i) => <circle key={i} cx={12 + i * (296 / 23)} cy={y} r="2" />)}</g>);
  if (index === 1) return <>{rails}<Drawn curves={observed} className="ink" delay={delay} /></>;
  return <>{rails}<g className="ink">{observed.flatMap((c) => dots(c, 14)).map((p, i) => <circle key={i} cx={p.x} cy={p.y} r="2.4" />)}</g><Drawn curves={imitated} className="blue" delay={delay} /></>;
}

function Card({ index }: { index: number }) {
  const ref = useRef<HTMLElement>(null);
  const [run, setRun] = useState(0); // 0 = not seen yet
  const delay = run === 1 ? index * 120 : 0;
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => e.isIntersecting && (setRun(1), io.disconnect()), { threshold: 0.35 });
    io.observe(ref.current!);
    return () => io.disconnect();
  }, []);
  const replay = () => setRun((n) => (n ? n + 1 : n));
  return (
    <article className="card" ref={ref} tabIndex={0} onMouseEnter={replay} onFocus={replay}>
      <span className="num" aria-hidden="true">{index + 1}</span>
      <svg viewBox="0 0 320 184" aria-hidden="true" className={run ? "play" : ""} key={run}><Art index={index} delay={delay} /></svg>
      <h3>{CARDS[index].title}</h3>
      <p>{CARDS[index].text}</p>
    </article>
  );
}

export function StepCards() {
  return <div className="cards">{CARDS.map((_, i) => <Card key={i} index={i} />)}</div>;
}
