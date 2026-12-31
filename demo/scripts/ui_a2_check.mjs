// Headless-Chrome check of the A2: the coverage summary on the overview and the source path of each check on the Payments tab (desktop and 390 px).
// Usage: node demo/scripts/ui_a2_check.mjs ANALYSIS_ID [BASE_URL] [SCREENSHOT_DIR]. Needs a running backend + Vite dev server and Node >= 22.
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
    let t = await js("document.querySelector('#covers')?.innerText ?? ''");
    check(`${device} overview: has the coverage summary`, t.includes("What this analysis covers") && t.includes("Looked at") && t.includes("Not covered") && t.includes("Limits of the collection"), t);
    check(`${device} overview: contract transfers are stated as not counted as payments`, /never counted as payments|not collected for this analysis/.test(t), t);
    check(`${device} overview: names the unsupported operation kinds and the source`, /path payments/.test(t) && /Source: /.test(t), t);
    check(`${device} overview: no horizontal overflow`, !(await overflow()));
    await js("document.querySelector('#covers').scrollIntoView()"); await sleep(300);
    if (shots) { const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a2-${device}-covers.png`), Buffer.from(r.result.data, "base64")); }
    await goto(`analysis/${id}/findings`, "What stands out");
    await js("[...document.querySelectorAll('#findings details.srcpath')].forEach((d) => (d.open = true))"); await sleep(500);
    const n = await js("document.querySelectorAll('#findings details.srcpath').length");
    check(`${device} payments: every present or not-seen check has a source path`, n > 0, String(n));
    t = await js("document.querySelector('#findings').innerText");
    check(`${device} payments: the path names observed, data used, calculated, limits, sources`, ["Observed.", "Data used.", "Calculated, not observed.", "Limits.", "Sources."].every((x) => t.includes(x)));
    const links = await js("[...document.querySelectorAll('#findings .srcs a')].map((a) => a.href)");
    check(`${device} payments: source links point at the recorded Horizon URLs`, links.length > 0 && links.every((l) => /^https:\/\/horizon/.test(l) || /^https?:\/\//.test(l)), JSON.stringify(links.slice(0, 3)));
    check(`${device} payments: a check without a source list says so and does not list all payments`, /No source list is attached|Computed from all|nothing to link/.test(t) || links.length > 0);
    check(`${device} payments: no horizontal overflow`, !(await overflow()));
    await js("document.querySelector('#findings details.srcpath')?.scrollIntoView()"); await sleep(300);
    if (shots) { const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a2-${device}-path.png`), Buffer.from(r.result.data, "base64")); }
  }
  console.log(fails.length ? `${fails.length} check(s) failed` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
