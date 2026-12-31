// Headless-Chrome check of the A3: the layered flow view (observed in, observed sent by the target, assumed steps), layers, keyboard, reduced motion, 390 px.
// Usage: node demo/scripts/ui_a3_check.mjs ANALYSIS_ID [BASE_URL] [SCREENSHOT_DIR]. Needs a running backend + Vite dev server and Node >= 22.
import { spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const id = process.argv[2], base = process.argv[3] ?? "http://localhost:5173", shots = process.argv[4];
const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = 9333 + Math.floor(Math.random() * 300);
const proc = spawn(chrome, ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "cdp-"))}`, "--no-first-run", "--window-size=1200,900", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, n = 0; const pending = new Map();
try {
  let target;
  for (let i = 0; i < 40 && !target; i++) { try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"); } catch {} if (!target) await sleep(300); }
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
  const send = (method, params = {}) => new Promise((r) => { const i = ++n; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const js = async (expr) => (await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result.result.value;
  const text = () => js("document.body.innerText");
  const fails = [];
  const check = (name, ok, extra = "") => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : " " + extra}`); if (!ok) fails.push(name); };
  await send("Runtime.enable"); await send("Page.enable");
  if (shots) mkdirSync(shots, { recursive: true });
  const goto = async (hash, ready) => {
    await send("Page.navigate", { url: `${base}/#/${hash}` });
    for (let i = 0; i < 40; i++) { await sleep(500); if ((await text()).includes(ready)) break; }
    await sleep(1200);
  };
  const shot = async (name) => { if (!shots) return; await js("window.scrollTo(0, 0)"); await sleep(200); const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, name), Buffer.from(r.result.data, "base64")); };
  const overflow = () => js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1");
  const view = async (width, height, mobile) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile });
  const api = base.replace("5173", "8000");
  const rec = await (await fetch(`${api}/analyses/${id}`)).json();
  const sent = rec.result.outgoing?.operations ?? [];
  const payers = new Set(rec.result.relationships.edges.map((e) => e.source));
  const expectBack = new Set(sent.filter((o) => payers.has(o.recipient)).map((o) => o.recipient)).size;
  const hasSteps = (rec.result.scenario?.plan.steps ?? []).length > 0;
  for (const [device, w, h, mobile] of [["desktop", 1440, 900, false], ["phone", 390, 800, true]]) {
    await view(w, h, mobile);
    await goto(`analysis/${id}/flow`, "Where the money moved");
    const q = (e) => js(`(${e})`);
    check(`${device} flow: three layer switches`, (await q("document.querySelectorAll('#flow .toolbar input[type=checkbox]').length")) === 3);
    check(`${device} flow: a return arrow is drawn only for payers the target really paid (${expectBack})`, (await q("document.querySelectorAll('#flow .trail.back').length")) === expectBack);
    check(`${device} flow: no arrow is drawn for the assumed steps`, (await q("document.querySelectorAll('#flow svg .assumed').length")) === 0);
    let t = await js("document.querySelector('#flow').innerText");
    check(`${device} flow: states what is not drawn`, t.includes("Path payments") && t.includes("does not say why money moved"));
    if (hasSteps) check(`${device} flow: assumed steps are listed apart and marked not observed`, t.includes("Assumed plan steps") && t.includes("not from the chain"));
    await js("document.querySelectorAll('#flow .toolbar input')[1].click()"); await sleep(200);
    check(`${device} flow: switching off the sent layer removes the arrows`, (await q("document.querySelectorAll('#flow .trail.back').length")) === 0);
    await js("document.querySelectorAll('#flow .toolbar input')[1].click()"); await sleep(200);
    await js("document.querySelectorAll('#flow .toolbar input')[0].click()"); await sleep(200);
    check(`${device} flow: switching off the incoming layer removes the incoming trails`, (await q("document.querySelectorAll('#flow .trail:not(.back)').length")) === 0);
    await js("document.querySelectorAll('#flow .toolbar input')[0].click()"); await sleep(200);
    if (hasSteps) {
      await js("(() => { const b = document.querySelector('#flow .steps button'); if (b.getAttribute('aria-pressed') === 'true') b.click(); })()"); await sleep(150);   // start from a closed step
      await js("document.querySelector('#flow .steps button').click()"); await sleep(200);
      t = await js("document.querySelector('#flow .steps').innerText");
      check(`${device} flow: choosing an assumed step says it was not observed and links the player`, t.includes("Not observed") && (await q("!!document.querySelector('#flow .steps a[href*=\"/player\"]')")));
    }
    // keyboard: focus a row and press Enter on the last one
    await js("(() => { const g = document.querySelectorAll('#flow g.edge'); g[g.length - 1].focus(); })()");
    await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 }); await sleep(300);
    check(`${device} flow: Enter on a row selects it`, (await q("document.querySelector('#flow g.edge:last-of-type')?.getAttribute('aria-pressed') ?? document.querySelectorAll('#flow g.edge[aria-pressed=true]').length")) !== null && (await q("document.querySelectorAll('#flow g.edge.on').length")) === 1);
    check(`${device} flow: the detail shows source links for what was selected`, (await q("document.querySelectorAll('#flow .detail a.chip').length")) > 0 || (await js("document.querySelector('#flow .detail').innerText")).includes("sent no counted payment"));
    check(`${device} flow: no horizontal overflow of the page`, !(await overflow()));
    await js("document.querySelector('#flow').scrollIntoView()"); await sleep(300);
    if (shots) { const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a3-${device}-flow.png`), Buffer.from(r.result.data, "base64")); }
  }
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
  await view(1440, 900, false); await goto(`analysis/${id}/flow`, "Where the money moved");
  check("reduced motion: the flow trails do not animate", (await js("[...document.querySelectorAll('#flow .trail')].every((p) => getComputedStyle(p).animationName === 'none')")));
  console.log(fails.length ? `${fails.length} check(s) failed` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
