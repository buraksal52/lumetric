// Headless-Chrome check of the A4: the side-by-side page. Usage: node demo/scripts/ui_a4_check.mjs COMPARABLE_LEFT COMPARABLE_RIGHT BLOCKED_OTHER [BASE_URL] [SHOT_DIR].
// Usage: node demo/scripts/ui_a4_check.mjs ANALYSIS_ID [BASE_URL] [SCREENSHOT_DIR]. Needs a running backend + Vite dev server and Node >= 22.
import { spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [L, R, X] = process.argv.slice(2, 5), base = process.argv[5] ?? "http://localhost:5173", shots = process.argv[6];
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
    await goto(`side-by-side/${L}/${R}`, "Two addresses side by side");
    let t = await text();
    check(`${device} ok pair: says they can be compared and lists the warnings`, /can be compared/.test(t) && t.includes("Warning."));
    check(`${device} ok pair: the data label of the synthetic accounts is shown on each side`, (t.match(/SYNTHETIC DEMO DATA/g) ?? []).length >= 2);
    check(`${device} ok pair: four metrics, observed and calculated kinds named`, t.includes("Payments counted") && t.includes("Plan estimate") && t.includes("calculated under assumptions") && t.includes("observed"));
    check(`${device} ok pair: a direction is stated for a comparable metric`, /(Left|Right) is higher|Equal/.test(t));
    check(`${device} ok pair: headings link to the full reports`, (await js(`[...document.querySelectorAll('.sbs-table thead a')].map((a) => a.getAttribute('href')).join()`)).includes(`#/analysis/${L}`));
    await js("[...document.querySelectorAll('.sbs details')].forEach((d) => (d.open = true))"); await sleep(200);
    t = await text();
    check(`${device} ok pair: the rules are listed, including the equal-period-length rule`, t.includes("The comparison rules") && t.includes("equal period lengths"));
    check(`${device} ok pair: no horizontal overflow`, !(await overflow()));
    if (shots) { await js("window.scrollTo(0,0)"); await sleep(200); const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a4-${device}-ok.png`), Buffer.from(r.result.data, "base64")); }
    await goto(`side-by-side/${L}/${X}`, "Two addresses side by side");
    t = await text();
    check(`${device} blocked pair: says it cannot be compared and states no difference`, t.includes("cannot be compared like for like") && !/(Left|Right) is higher/.test(t));
    check(`${device} blocked pair: names the period-length reason and keeps the values`, t.includes("Period lengths differ") && /Not compared/.test(t) && /\d/.test(await js("document.querySelector('.sbs-table tbody td').innerText")));
    check(`${device} blocked pair: no horizontal overflow`, !(await overflow()));
    if (shots) { await js("window.scrollTo(0,0)"); await sleep(200); const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a4-${device}-blocked.png`), Buffer.from(r.result.data, "base64")); }
  }
  await goto("history", "Analysis history");
  check("history: the Side by side link is disabled until two rows are ticked", (await js("document.querySelector('a.btn[href^=\"#/side-by-side\"]') === null && !!document.querySelector('a.btn.disabled')")));
  await js("document.querySelectorAll('tbody input[type=checkbox]')[0].click(); document.querySelectorAll('tbody input[type=checkbox]')[1].click()"); await sleep(300);
  check("history: with two rows ticked it links to the side-by-side page", (await js("document.querySelector('a.btn[href^=\"#/side-by-side/\"]') !== null")));
  const f = await (await fetch(base.replace("5173", "8000") + `/analyses/${L}`)).json();
  check("the stored report of a side was not changed by viewing the comparison", f.id === L && f.status === "complete");
  console.log(fails.length ? `${fails.length} check(s) failed` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
