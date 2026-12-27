import { useEffect, useRef } from "react";
import { reducedMotion } from "./motion";

const FOREST = "#33634f", CORAL = "#e8654a", LILAC = "#c3a8f4";

/** Decorative only: payment trails converging on one target, and one trail flowing back out. No data is plotted. */
export function HeroStreams() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext("2d")!;
    let w = 0, h = 0, frame = 0, mx = 0, visible = true;

    const resize = () => {
      const r = canvas.getBoundingClientRect(), d = window.devicePixelRatio || 1;
      w = r.width; h = r.height;
      canvas.width = w * d; canvas.height = h * d;
      ctx.setTransform(d, 0, 0, d, 0, 0);
    };

    const N = 21;
    const draw = (time: number) => {
      const t = reducedMotion() ? 0 : time / 1000;
      ctx.clearRect(0, 0, w, h);
      const hub = { x: w * 0.47 + mx * 8, y: h * 0.88 };
      for (let i = 0; i < N; i++) {
        const u = i / (N - 1);
        // endpoints fan from the left edge, across the top, to the right edge
        const a = Math.PI * (1.02 - u * 1.04);
        const end = { x: hub.x + Math.cos(a) * w * 0.82 + mx * 30, y: hub.y - Math.sin(a) * h * 1.02 };
        const sway = Math.sin(t * 0.6 + i * 1.7) * 9;
        const c = { x: hub.x + (end.x - hub.x) * 0.16 + sway, y: hub.y + (end.y - hub.y) * 0.62 };
        const at = (k: number) => ({
          x: (1 - k) ** 2 * hub.x + 2 * (1 - k) * k * c.x + k * k * end.x,
          y: (1 - k) ** 2 * hub.y + 2 * (1 - k) * k * c.y + k * k * end.y,
        });
        const back = i === 12;
        const dots = Math.round(Math.hypot(end.x - hub.x, end.y - hub.y) / 11);
        const flow = (t * (back ? -0.55 : 0.4) + i * 0.13) % 1; // trails drift toward the hub; the coral one away
        for (let j = 0; j < dots; j++) {
          const k = (((j - flow) / dots) % 1 + 1) % 1;
          const p = at(k);
          const big = j % 9 === 0;
          ctx.fillStyle = back ? CORAL : FOREST;
          ctx.beginPath();
          ctx.arc(p.x, p.y, big ? 4.6 : 1.4 + k * 1.3, 0, Math.PI * 2);
          ctx.fill();
        }
        if (i % 2 === 0) {
          const p = at(1 - ((t * 0.07 + i * 0.29) % 1));
          ctx.fillStyle = LILAC;
          ctx.fillRect(p.x + 4, p.y - 5, 10, 10);
        }
      }
      ctx.fillStyle = FOREST;
      for (let i = 0; i < 90; i++) {
        const r = Math.sqrt(i) * 4.4, a = i * 2.399 + t * 0.12;
        ctx.beginPath();
        ctx.arc(hub.x + Math.cos(a) * r, hub.y + Math.sin(a) * r * 0.55, i % 7 ? 2.2 : 4, 0, Math.PI * 2);
        ctx.fill();
      }
      if (!reducedMotion() && visible) frame = requestAnimationFrame(draw);
    };

    const move = (e: PointerEvent) => { mx = e.clientX / window.innerWidth - 0.5; };
    const ro = new ResizeObserver(() => { resize(); if (reducedMotion()) draw(0); });
    ro.observe(canvas);
    const io = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      cancelAnimationFrame(frame);
      if (visible) frame = requestAnimationFrame(draw);
    });
    io.observe(canvas);
    window.addEventListener("pointermove", move);
    return () => { cancelAnimationFrame(frame); ro.disconnect(); io.disconnect(); window.removeEventListener("pointermove", move); };
  }, []);

  return <canvas ref={ref} className="hero-canvas" aria-hidden="true" />;
}
