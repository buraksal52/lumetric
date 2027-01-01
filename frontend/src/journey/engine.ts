// The disc stage: physics and drawing ported from the design reference. It is told what to show (a Scene); discs are
// matched by id, so the same disc travels from one layout to the next.
import { discScale, type Mode, type Scale } from "./scale.ts";

const INK = "#16181D", BG = "#F4F4F2", BLUE = "#2F45DB", TINT = "#E3E8FF", MUTE = "#565B66";
const SERIF = '"Newsreader Variable", serif', SANS = '"Instrument Sans Variable", sans-serif';

export type SceneDisc = { id: string; amount: number; text: string; tip: string; column?: number; from?: string };
export type Scene = {
  mode: Mode;
  discs: SceneDisc[];
  /** XLM; `text` is the label above the cost dot */
  cost: { amount: number; stroops: number; format: (stroops: number) => string } | null;
  reward: { amount: number; text: string } | null;
  /** time layout: text between neighbouring payments */
  gap?: string;
  /** payer layouts */
  columns?: { label: string; share?: number; linked?: boolean }[];
  hub?: string;
};

type Body = {
  id: string; kind: "pay" | "cost" | "reward"; x: number; y: number; vx: number; vy: number; r: number; R: number;
  in: boolean; disc?: SceneDisc; tx: number; ty: number; mx: number; my: number; order: number;
};

const body = (id: string, kind: Body["kind"]): Body => ({ id, kind, x: 0, y: -300, vx: 0, vy: 0, r: 0, R: 0, in: false, tx: 0, ty: 0, mx: 0, my: 0, order: 0 });

export function createStage(canvas: HTMLCanvasElement, tip: HTMLElement, still: () => boolean) {
  const cx = canvas.getContext("2d")!;
  let W = 0, H = 0, F = 0, L = 0, R = 0;
  let scene: Scene = { mode: "pile", discs: [], cost: null, reward: null };
  let scale: Scale = { k: 0, lane: 0, radius: () => 0 };
  let laneW = 0, over = 0, leaving = false, drag: Body | null = null;
  let tops: number[] = [];
  const bodies = new Map<string, Body>();
  let shown = 0, roll: { from: number; to: number; start: number } | null = null;
  let raf = 0, last = 0, quiet = 0, poked = 0, visible = true;

  const pays = () => [...bodies.values()].filter((b) => b.kind === "pay").sort((a, b) => a.order - b.order);
  const all = () => [...pays(), ...["reward", "cost"].flatMap((id) => (bodies.has(id) ? [bodies.get(id)!] : []))].sort((a, b) => (a.kind === "reward" ? -1 : b.kind === "reward" ? 1 : 0));
  const slot = (i: number) => L + (R - laneW - L) * [0.5, 0.34, 0.68, 0.74, 0.3, 0.58, 0.42, 0.8, 0.22][i % 9];

  function layout() {
    const columns = (scene.columns ?? []).map((_, i) => scene.discs.filter((d) => d.column === i).map((d) => d.amount));
    // in time order, the disc that stands for many payments is not part of the row
    const aside = scene.mode === "time" ? scene.discs.find((d) => d.id === "rest") : undefined;
    scale = discScale({
      mode: scene.mode, values: scene.discs.filter((d) => d !== aside).map((d) => d.amount), aside: aside?.amount, columns, cost: scene.cost?.amount ?? null,
      reward: scene.reward?.amount ?? null, width: R - L, floor: F,
    });
    const list = pays();
    for (const b of list) b.R = scale.radius(b.disc!.amount);
    const cost = bodies.get("cost"), reward = bodies.get("reward");
    if (cost) cost.R = scale.radius(scene.cost!.amount);
    if (reward) reward.R = scale.radius(scene.reward!.amount);
    laneW = scene.cost ? Math.max(scale.lane, (cost?.R ?? 0) * 2 + 16) + (scene.mode === "pile" ? 0 : W < 480 ? 14 : 34) : 0;
    const ww = R - L - laneW;
    if (scene.mode === "time") {
      const row = list.filter((b) => b.disc !== aside);
      row.forEach((b, i) => { b.tx = L + (ww * (i + 0.5)) / row.length; b.ty = F * 0.45; });
      for (const b of list) if (b.disc === aside) { b.tx = L + ww / 2; b.ty = F - b.R; }
    }
    if (scene.mode === "payers") {
      const n = scene.columns!.length;
      tops = Array(n).fill(0);
      [...list].sort((a, b) => b.disc!.amount - a.disc!.amount).forEach((b) => {
        const c = b.disc!.column!;
        b.tx = L + (ww / n) * (c + 0.5); b.ty = F - tops[c] - b.R; tops[c] += 2 * b.R;
      });
    }
    if (cost) cost.x = Math.min(Math.max(cost.x, R - laneW + cost.R), R - cost.R);
  }

  function step(dt: number) {
    const list = all();
    for (const b of list) {
      b.r += (b.R - b.r) * (1 - Math.exp(-dt * 10));
      if (b === drag) { b.vx = (b.mx - b.x) * 14; b.vy = (b.my - b.y) * 14; }
      else if (leaving && b.kind !== "reward") b.vy -= 5200 * dt;
      else if (b.kind === "pay" && scene.mode !== "pile") { b.vx += ((b.tx - b.x) * 120 - b.vx * 16) * dt; b.vy += ((b.ty - b.y) * 120 - b.vy * 16) * dt; }
      else { b.vy += 2400 * dt; b.vx *= Math.exp(-dt * 0.8); }
      b.x += b.vx * dt; b.y += b.vy * dt;
    }
    const live = list.filter((b) => b.r > 0.1);
    for (let t = 0; t < 7; t++) {
      if (scene.mode === "pile" && !leaving) for (let i = 0; i < live.length; i++) for (let j = i + 1; j < live.length; j++) {
        const a = live[i], b = live[j];
        if (a.kind === "cost" || b.kind === "cost") continue;
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 0.01, o = a.r + b.r - d;
        if (o <= 0) continue;
        const nx = dx / d, ny = dy / d, ma = a.r * a.r, mb = b.r * b.r, wa = mb / (ma + mb), wb = 1 - wa;
        a.x -= nx * o * wa; a.y -= ny * o * wa; b.x += nx * o * wb; b.y += ny * o * wb;
        const rv = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
        if (rv < 0) { const e = rv < -90 ? 1.35 : 1; a.vx += nx * rv * e * wa; a.vy += ny * rv * e * wa; b.vx -= nx * rv * e * wb; b.vy -= ny * rv * e * wb; }
      }
      if (!leaving) for (const b of live) {
        const lo = (b.kind === "cost" ? R - laneW : L) + b.r, hi = (b.kind === "cost" ? R : R - laneW) - b.r;
        if (b.y > F - b.r) { b.y = F - b.r; if (b.vy > 0) b.vy = b.vy > 140 ? -b.vy * 0.36 : 0; b.vx *= 0.985; }
        if (b.y > b.r + 3) b.in = true;
        if (b.in && b.y < b.r + 3) { b.y = b.r + 3; if (b.vy < 0) b.vy = 0; }
        if (b.x < lo) { b.x = lo; if (b.vx < 0) b.vx *= -0.4; }
        if (b.x > hi) { b.x = hi; if (b.vx > 0) b.vx *= -0.4; }
      }
    }
    over += ((scene.mode === "pile" ? 0 : 1) - over) * (1 - Math.exp(-dt * 6));
  }

  const serif = (p: number) => (cx.font = `400 ${p}px ${SERIF}`);
  const sans = (p: number, w = 600) => (cx.font = `${w} ${p}px ${SANS}`);
  const line = (a: number, b: number, c: number, d: number) => { cx.beginPath(); cx.moveTo(a, b); cx.lineTo(c, d); cx.stroke(); };

  function draw() {
    if (!W) return;
    cx.clearRect(0, 0, W, H);
    cx.textAlign = "center";
    const ww = R - laneW - L, sm = W < 480, list = pays();
    cx.strokeStyle = INK; cx.lineWidth = 2; line(0, F + 1, W, F + 1);
    if (scene.mode !== "pile" && list.length) {
      cx.globalAlpha = Math.min(1, over * 1.1); cx.fillStyle = INK; cx.lineWidth = 2;
      if (scene.mode === "time") {
        const row = list.filter((b) => b.disc!.id !== "rest");
        const n = row.length, g = ww / n, y = F * 0.45 + Math.max(...row.map((b) => b.R)) + 32;
        line(L, F * 0.45, L + ww, F * 0.45);
        sans(sm ? 14 : 18);
        const each = g >= cx.measureText(scene.gap ?? "").width + 10;
        for (let i = 0; i < n; i++) {
          const x = L + g * (i + 0.5);
          line(x, y - 8, x, y + 8);
          if (i < n - 1) {
            line(x, y, x + g * Math.min(1, Math.max(0, over * n - i)), y);
            if (each) cx.fillText(scene.gap ?? "", x + g / 2, y + 28);
          }
        }
        if (!each) cx.fillText(`${scene.gap} between payments`, L + ww / 2, y + 30);
      } else if (scene.columns) {
        const cols = scene.columns, n = cols.length;
        if (scene.hub) {
          const ty = F * 0.14;
          cols.forEach((c, p) => {
            if (!c.linked) return;
            const x = L + (ww / n) * (p + 0.5), y = F - tops[p];
            line(L + ww / 2, ty, L + ww / 2 + (x - L - ww / 2) * over, ty + (y - ty) * over);
          });
          sans(sm ? 15 : 18);
          const tw = cx.measureText(scene.hub).width + 36;
          cx.beginPath(); cx.roundRect(L + ww / 2 - tw / 2, ty - 22, tw, 44, 22); cx.fill();
          cx.fillStyle = "#fff"; cx.fillText(scene.hub, L + ww / 2, ty + 6);
        } else {
          cols.forEach((c, p) => {
            const x = L + (ww / n) * (p + 0.5), y = F - tops[p];
            cx.fillStyle = INK; serif(Math.min(sm ? 28 : 58, (ww / n) * 0.34));
            cx.fillText(`${Math.floor((c.share ?? 0) * over + 0.01)}%`, x, y - 36);
            sans(sm || n > 3 ? 12 : 16, 500); cx.fillStyle = MUTE;
            const label = sm && n > 3 && c.label.includes("…") ? `${c.label.slice(0, 4)}…` : c.label;
            cx.fillText(label, x, y - 14, ww / n - 4);
          });
        }
      }
      cx.globalAlpha = 1;
    }
    for (const b of all()) {
      if (b.r < 0.3 && b.kind !== "cost") continue;
      cx.beginPath();
      if (b.kind === "reward") { cx.arc(b.x, b.y, Math.max(1, b.r - 1), 0, 7); cx.fillStyle = TINT; cx.fill(); cx.lineWidth = 2; cx.strokeStyle = BLUE; cx.stroke(); }
      else {
        cx.arc(b.x, b.y, b.r, 0, 7); cx.fillStyle = b.kind === "cost" ? BLUE : INK; cx.fill();
        if (b.kind === "pay" && b.r > 3) { cx.lineWidth = 1.5; cx.strokeStyle = BG; cx.stroke(); }
      }
      if (b.kind === "pay" && b.r > 17) {
        const text = b.disc!.text, p = Math.min(b.r * 0.58, 56, (b.r * 3) / text.length);
        serif(p); cx.fillStyle = "#fff"; cx.fillText(text, b.x, b.y + p * 0.33);
      }
      if (b.kind === "reward" && b.r > 34) {
        const text = scene.reward!.text, p = Math.min(b.r * 0.5, 84, (b.r * 2.9) / text.length);
        serif(p); cx.fillStyle = BLUE; cx.fillText(text, b.x, b.y + p * 0.3);
        if (b.r > 64) { sans(15, 550); cx.fillText("XLM reward", b.x, b.y + p * 0.3 + 24); }
      }
    }
    const cost = bodies.get("cost");
    if (cost && scene.cost && !leaving && cost.y > 0) {
      const s = cost.r < 30, t = cost.y - cost.r, ly = s ? t - (sm ? 56 : 96) : t - 14;
      const label = scene.cost.format(Math.round(shown));
      serif(sm ? 22 : 30);
      const half = cx.measureText(label).width / 2 + 2;
      const x = Math.min(Math.max(cost.x, R - Math.max(laneW, half * 2) + half), R - Math.max(54, half));
      cx.strokeStyle = cx.fillStyle = BLUE; cx.lineWidth = 2;
      if (s) line(cost.x, t - 6, cost.x, ly + 10);
      cx.fillText(label, x, ly - 20);
      sans(sm ? 13 : 15, 500); cx.fillText("to reproduce", x, ly);
    }
  }

  function settle() {
    if (roll) { shown = roll.to; roll = null; }
    for (let i = 0; i < 1100; i++) step(1 / 120);
    draw();
  }

  /** The loop runs only while something moves and the stage can be seen. */
  function frame(now: number) {
    raf = 0;
    const dt = Math.max(0, Math.min((now - last) / 1000, 0.032));
    last = now;
    const list = all();
    const before = list.map((b) => [b.x, b.y, b.r]);
    for (let i = 0; i < 3; i++) step(dt / 3);
    if (roll) {
      const t = Math.max(0, Math.min(1, (now - roll.start) / 650));
      shown = roll.from + (roll.to - roll.from) * (1 - (1 - t) ** 4);
      if (t === 1) roll = null;
    }
    draw();
    const moved = Math.max(0, ...list.map((b, i) => Math.max(Math.abs(b.x - before[i][0]), Math.abs(b.y - before[i][1]), Math.abs(b.r - before[i][2]))));
    quiet = moved < 0.08 && !roll && !drag && !leaving && Math.abs((scene.mode === "pile" ? 0 : 1) - over) < 0.01 ? quiet + 1 : 0;
    // after a few quiet frames (or, for a pile that keeps trembling, a few seconds) stop asking for frames
    if (quiet < 24 && (drag || now - poked < 7000)) raf = requestAnimationFrame(frame);
    canvas.dataset.running = String(!!raf);
  }

  function wake() {
    quiet = 0;
    poked = performance.now();
    if (still()) return settle();
    if (raf || !visible || !W) return;
    last = performance.now();
    raf = requestAnimationFrame(frame);
    canvas.dataset.running = "true";
  }

  function stop() { cancelAnimationFrame(raf); raf = 0; canvas.dataset.running = "false"; }

  function size() {
    const r = canvas.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const d = window.devicePixelRatio || 1, before = W;
    W = r.width; H = r.height; canvas.width = W * d; canvas.height = H * d; cx.setTransform(d, 0, 0, d, 0, 0);
    L = 4; R = W - 4; F = H - (window.innerWidth > 860 ? 44 : 14);
    layout();
    if (before && before !== W) for (const b of bodies.values()) b.x *= W / before;
    if (!before) place();
    draw();
    wake();
  }

  /** Drop everything in from above, one after another. */
  function place() {
    pays().forEach((b, i) => { b.x = slot(i); b.y = -Math.min(120 + i * 190, 1400 + i * 40); b.in = false; b.vx = b.vy = 0; });
    const cost = bodies.get("cost");
    if (cost) { cost.x = R - laneW / 2; cost.y = -900; cost.vy = 0; }
  }

  function set(next: Scene) {
    const changedMode = next.mode !== scene.mode || !!next.hub !== !!scene.hub;
    const previous = new Map(bodies);
    const wasCost = scene.cost;
    scene = next;
    leaving = false;
    if (changedMode) over = 0;
    const ids = new Set(next.discs.map((d) => d.id));
    for (const [id, b] of bodies) if (b.kind === "pay" && !ids.has(id)) bodies.delete(id);
    const fresh: Body[] = [];
    next.discs.forEach((disc, order) => {
      let b = bodies.get(disc.id);
      if (!b) {
        b = body(disc.id, "pay");
        const parent = disc.from ? previous.get(disc.from) : undefined;
        // parts of the merged disc start where it was; the merged disc starts where its parts were
        const part = disc.id === "rest" ? [...previous.values()].find((p) => p.id.startsWith("rest:")) : undefined;
        const origin = parent ?? part;
        if (origin) Object.assign(b, { x: origin.x, y: origin.y, r: origin.r, in: true }); else fresh.push(b);
        bodies.set(disc.id, b);
      }
      b.disc = disc;
      b.order = order;
    });
    for (const id of ["cost", "reward"] as const) {
      if (!next[id]) bodies.delete(id);
      else if (!bodies.has(id)) { bodies.set(id, body(id, id)); fresh.push(bodies.get(id)!); }
    }
    layout();
    for (const b of fresh) {
      b.in = false;
      if (b.kind === "cost") { b.x = R - laneW / 2; b.y = -20; b.vy = 300; }
      else if (b.kind === "reward") { b.x = L + (R - laneW - L) * 0.5; b.y = -F * 0.35; b.vy = 0; }
      else { b.x = slot(b.order); b.y = -b.R - (fresh.length > 1 ? b.order * 60 : 0); b.vy = 500; }
    }
    if (next.cost) {
      const to = next.cost.stroops;
      if (!wasCost) shown = 0;
      if (still()) shown = to;
      else if (!wasCost || wasCost.stroops !== to) roll = { from: shown, to, start: performance.now() };
    }
    wake();
  }

  function leave() {
    if (still()) return;
    leaving = true;
    wake();
  }

  function hop(all_: boolean) {
    if (still()) return;
    all().forEach((b, i) => { b.vy -= (all_ ? 900 : 320) + i * (all_ ? 50 : 20) * Math.min(1, 8 / (bodies.size || 1)); });
    wake();
  }

  const at = (e: PointerEvent | Touch) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top] as const; };
  const hit = (x: number, y: number) => all().filter((b) => b.r && Math.hypot(b.x - x, b.y - y) < Math.max(b.r, 16)).sort((a, b) => a.r - b.r)[0];

  canvas.onpointerdown = (e) => {
    const [x, y] = at(e), b = hit(x, y);
    if (!b || still()) return;
    drag = b; b.mx = x; b.my = y;
    canvas.setPointerCapture(e.pointerId);
    wake();
  };
  canvas.onpointermove = (e) => {
    const [x, y] = at(e);
    if (drag) { drag.mx = x; drag.my = y; wake(); }
    const b = drag ?? hit(x, y);
    canvas.style.cursor = drag ? "grabbing" : b ? "grab" : "";
    tip.hidden = !(b && b.kind === "pay");
    if (!tip.hidden) {
      tip.textContent = b!.disc!.tip;
      tip.style.left = `${Math.max(0, Math.min(x + 14, W - tip.offsetWidth - 4))}px`;
      tip.style.top = `${Math.max(y - 48, 4)}px`;
    }
  };
  canvas.onpointerup = canvas.onpointercancel = () => { drag = null; wake(); };
  canvas.onpointerleave = () => { tip.hidden = true; };
  // a finger that lands on a disc drags it; anywhere else it scrolls the page
  const touch = (e: TouchEvent) => { const [x, y] = at(e.touches[0]); if (!still() && hit(x, y)) e.preventDefault(); };
  canvas.addEventListener("touchstart", touch, { passive: false });

  const resize = new ResizeObserver(size);
  resize.observe(canvas);
  const seen = new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) wake(); else stop(); });
  seen.observe(canvas);
  void document.fonts?.ready.then(() => { draw(); });

  return {
    set, leave, hop,
    destroy() { stop(); resize.disconnect(); seen.disconnect(); canvas.removeEventListener("touchstart", touch); },
  };
}
export type Stage = ReturnType<typeof createStage>;
