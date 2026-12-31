// Headless-Chrome check of the cost-range panel, the contract-transfers panel and the batch ranking (MODEL-10, DATA-05, REPORT-08) against a running backend + Vite dev server, via the Chrome DevTools Protocol
// (no extra packages; needs Node >= 22 for the global WebSocket). Usage: node demo/scripts/ui_cdp_check.mjs ANALYSIS_ID [BASE_URL]; the batch part also needs two analyses that carry decision cards, passed as the env var BATCH_IDS=idA,idB
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const id = process.argv[2], base = process.argv[3] ?? "http://localhost:5173";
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
  const openTab = async (tab, ready) => {
    await send("Page.navigate", { url: `${base}/#/analysis/${id}/${tab}` });
    for (let i = 0; i < 40; i++) { await sleep(500); if ((await js("document.querySelector('[role=tabpanel]:not([hidden])')?.innerText ?? ''")).includes(ready)) break; }
    for (let i = 0; i < 2; i++) { await js("[...document.querySelectorAll('[role=tabpanel]:not([hidden]) details')].filter((d) => !d.open).forEach((d) => (d.open = true))"); await sleep(700); }
  };
  const visible = () => js("document.querySelector('[role=tabpanel]:not([hidden])').innerText");
  await openTab("cost", "What it would cost");
  let t = await visible();
  check("cost range panel is shown with editable bounds", t.includes("Cost range (Monte Carlo)") && (await js("[...document.querySelectorAll('input')].filter((i) => i.getAttribute('aria-label')?.endsWith(' low')).length")) >= 3);
  const run = async () => { await js("[...document.querySelectorAll('button')].find((b) => b.textContent === 'Show range').click()"); await sleep(2500); return visible(); };
  await js("(() => { const i = document.querySelector('input[aria-label=\"Seed\"]'); const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; set.call(i, '42'); i.dispatchEvent(new Event('input', { bubbles: true })); })()");
  const cell = () => js("[...document.querySelectorAll('table')].find((t) => t.innerText.toLowerCase().includes('lowest sample'))?.innerText ?? ''");
  t = await run(); const first = await cell();
  check("range is shown with percentiles, the seed and the statement", first.includes("P50") && t.includes("Seed 42, 1000 samples") && t.includes("not a probability"), first);
  await run(); check("same seed gives the same table in the browser", first !== "" && (await cell()) === first);
  await js("(() => { const i = document.querySelector('input[aria-label=\"Seed\"]'); const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; set.call(i, '43'); i.dispatchEvent(new Event('input', { bubbles: true })); })()");
  await run(); check("another seed gives another table", (await cell()) !== first);
  await js("(() => { const i = document.querySelector('input[aria-label=\"Samples\"]'); const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; set.call(i, '0'); i.dispatchEvent(new Event('input', { bubbles: true })); })()");
  t = await run(); check("invalid sample count is refused with a message", t.includes("Samples must be a whole number"));
  await openTab("payments", "Where the money moved");
  t = await visible();
  check("contract transfers panel says they are not payments", t.includes("Contract transfers (observed, not counted as payments)") && t.includes("Transfers to the target"));
  check("signals appear in 'What stands out' with the no-verdict hint and a too-little-data group, and no verdict wording", t.includes("What stands out") && t.includes("does not by itself show common control") && t.includes("Too little data to tell") && !/\bfraud(ulent)?\b.*detected|suspicious address/i.test(t));
  let pick = "";
  const ids = (process.env.BATCH_IDS ?? "").split(",").filter(Boolean);
  if (ids.length >= 2) {
    await send("Page.navigate", { url: `${base}/#/history` });
    await sleep(2500);
    check("rank button is disabled with fewer than two rows ticked", await js("[...document.querySelectorAll('button')].find((b) => b.textContent.startsWith('Rank selected')).disabled"));
    pick = "(() => { for (const id of " + JSON.stringify(ids) + ") { const row = [...document.querySelectorAll('tbody tr')].find((r) => r.innerHTML.includes(id)); row?.querySelector('input[type=checkbox]').click(); } })()";
    await js(pick);
    await sleep(300);
    await js("[...document.querySelectorAll('button')].find((b) => b.textContent.startsWith('Rank selected')).click()");
    for (let i = 0; i < 20; i++) { await sleep(500); t = await text(); if (t.includes("Ranking by reward against estimate")) break; }
    await sleep(500); t = await text();
    check("ranking table with rank 1 and 2 and the limits", t.includes("Ranking by reward against estimate") && /\b1\b[\s\S]*\b2\b/.test(t) && t.includes("not a fraud verdict"), t.slice(t.indexOf("Ranking"), t.indexOf("Ranking") + 600));
    check("compare button stays tied to exactly two rows", !(await js("[...document.querySelectorAll('button')].find((b) => b.textContent.startsWith('Compare')).disabled")));
  } else console.log("skip batch ranking (no BATCH_IDS)");
  // phone width for the new panels
  await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 800, deviceScaleFactor: 2, mobile: true });
  await openTab("cost", "What it would cost");
  const overflow = await js("(() => { const w = document.documentElement.clientWidth; return [...document.querySelectorAll('[role=tabpanel]:not([hidden]) *')].filter((e) => { const r = e.getBoundingClientRect(); if (r.width === 0 || r.right <= w + 1) return false; let p = e.parentElement; while (p) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll') return false; p = p.parentElement; } return true; }).slice(0, 5).map((e) => e.tagName + '.' + e.className); })()");
  check("cost tab with the range panel has no horizontal overflow at 390 px", overflow.length === 0, JSON.stringify(overflow));
  await openTab("payments", "Where the money moved");
  const o3 = await js("(() => { const w = document.documentElement.clientWidth; return [...document.querySelectorAll('[role=tabpanel]:not([hidden]) *')].filter((e) => { const r = e.getBoundingClientRect(); if (r.width === 0 || r.right <= w + 1) return false; let p = e.parentElement; while (p) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll') return false; p = p.parentElement; } return true; }).slice(0, 5).map((e) => e.tagName + '.' + e.className); })()");
  check("payments tab with the contract-transfers panel has no horizontal overflow at 390 px", o3.length === 0, JSON.stringify(o3));
  if (ids.length >= 2) {
    await send("Page.navigate", { url: `${base}/#/history` }); await sleep(2000);
    await js(pick); await sleep(300);
    await js("[...document.querySelectorAll('button')].find((b) => b.textContent.startsWith('Rank selected')).click()"); await sleep(1500);
    const o2 = await js("(() => { const w = document.documentElement.clientWidth; return [...document.querySelectorAll('.page *, .panel *')].filter((e) => { const r = e.getBoundingClientRect(); if (r.width === 0 || r.right <= w + 1) return false; let p = e.parentElement; while (p) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll') return false; p = p.parentElement; } return true; }).slice(0, 5).map((e) => e.tagName + '.' + e.className); })()");
    check("ranking table has no horizontal overflow at 390 px", o2.length === 0, JSON.stringify(o2));
  }
  console.log(fails.length ? `${fails.length} FAILED` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
