import { useEffect, useRef, useState, type ReactNode } from "react";

export const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Counts up to an integer value; the final frame is always the exact input. */
export function useCountUp(value: number, ms = 900) {
  const [shown, setShown] = useState(reducedMotion() ? value : 0);
  useEffect(() => {
    if (reducedMotion()) return setShown(value);
    let frame = 0;
    const start = performance.now();
    const tick = (t: number) => {
      const k = Math.min(1, (t - start) / ms);
      setShown(k === 1 ? value : Math.round(value * (1 - (1 - k) ** 3)));
      if (k < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, ms]);
  return shown;
}

export function Reveal({ children, className = "", id }: { children: ReactNode; className?: string; id?: string }) {
  const ref = useRef<HTMLElement>(null);
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => e.isIntersecting && (setSeen(true), io.disconnect()), { rootMargin: "0px 0px -40px 0px" });
    io.observe(ref.current!);
    return () => io.disconnect();
  }, []);
  return <section id={id} ref={ref} className={`reveal ${seen ? "in" : ""} ${className}`}>{children}</section>;
}

/** Moves a number from its previous value to the new one; the first value shows at once. */
export function useTween(value: number, ms = 300) {
  const [shown, setShown] = useState(value);
  const from = useRef(value);
  useEffect(() => {
    const start = performance.now(), a = from.current;
    if (a === value) return;
    if (reducedMotion()) { from.current = value; return setShown(value); }
    let frame = 0;
    const tick = (t: number) => {
      const k = Math.max(0, Math.min(1, (t - start) / ms));
      const v = k === 1 ? value : Math.round(a + (value - a) * (1 - (1 - k) ** 3));
      from.current = v;
      setShown(v);
      if (k < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, ms]);
  return shown;
}
