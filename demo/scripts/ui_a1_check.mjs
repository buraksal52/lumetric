// Headless-Chrome check of the A1 wording: the main sentence and the estimate-support label (overview, evidence tab, share view; desktop and 390 px).
// Usage: node demo/scripts/ui_a1_check.mjs ANALYSIS_ID [BASE_URL] [SCREENSHOT_DIR]. Needs a running backend + Vite dev server and Node >= 22.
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
  for (const [device, w, h, mobile] of [["desktop", 1440, 900, false], ["phone", 390, 800, true]]) {
    await view(w, h, mobile);
    await goto(`analysis/${id}`, "could be reproduced");
    let t = await text();
    check(`${device} overview: states the plan, the metrics and the amount`, /Under this hypothetical plan, the selected payment metrics could be reproduced for about/.test(t));
    check(`${device} overview: no longer says the activity "would cost"`, !/would cost about|Imitating this activity/.test(t));
    check(`${device} overview: scope line says not evidence and not a minimum`, t.includes("not evidence of how the observed payments were made") && t.includes("not the lowest possible cost"));
    check(`${device} overview: estimate support is named, rule-based and not a probability`, /Estimate support: (Strong|Moderate|Limited)/.test(t) && t.includes("rule-based, not a probability or a guarantee"));
    check(`${device} overview: the old wording "confidence" is gone from the page`, !/confidence/i.test(t));
    check(`${device} overview: no horizontal overflow`, !(await overflow()));
    if (!mobile) check("desktop overview: the reward check starts inside the first 900 px", (await js("document.getElementById('decision')?.getBoundingClientRect().top ?? 99999")) < 900);
    await shot(`a1-${device}-overview.png`);
    await goto(`analysis/${id}/confidence`, "Estimate support");
    t = await js("document.querySelector('[role=tabpanel]:not([hidden])').innerText");
    check(`${device} evidence: section is named Estimate support and says what the label is not`, t.includes("Estimate support") && t.includes("What this label is not") && t.includes("not a probability of fraud") && t.includes("not a statistical confidence level"));
    await js("[...document.querySelectorAll('[role=tabpanel]:not([hidden]) details')].forEach((d) => (d.open = true))"); await sleep(400);
    t = await js("document.querySelector('[role=tabpanel]:not([hidden])').innerText");
    check(`${device} evidence: lists what can lower it and uses Moderate/Limited names for caps`, t.includes("What can lower it") && /Limits estimate support to (Moderate|Limited)/.test(t));
    check(`${device} evidence: no horizontal overflow`, !(await overflow()));
    await shot(`a1-${device}-evidence.png`);
  }
  await view(1440, 900, false);
  await goto(`share/${id}`, "Estimate support");
  const st = await text();
  check("share view: heading reads Estimate support", /Estimate support: (Strong|Moderate|Limited)/.test(st) && !/Confidence:/.test(st));
  console.log(fails.length ? `${fails.length} check(s) failed` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
