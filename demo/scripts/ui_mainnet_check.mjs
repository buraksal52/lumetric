// DATA-06: the report for a read-only public-network (Mainnet) analysis, a small one and a large partial one, headless Chrome via CDP.
// Usage: node demo/scripts/ui_mainnet_check.mjs SMALL_ID BUSY_ID [BASE_URL] (analyses made with use_network_parameters; Mainnet is read only)
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [small, busy] = process.argv.slice(2, 4), base = process.argv[4] ?? "http://localhost:5173";
if (!busy) { console.error("usage: ui_mainnet_check.mjs SMALL_ID BUSY_ID [BASE_URL]"); process.exit(2); }
const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = 9100 + Math.floor(Math.random() * 300);
const proc = spawn(chrome, ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "cdp-"))}`, "--no-first-run", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, n = 0; const pending = new Map(); const fails = [];
const check = (name, ok, extra = "") => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : " " + extra}`); if (!ok) fails.push(name); };
try {
  let t;
  for (let i = 0; i < 40 && !t; i++) { try { t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === "page"); } catch {} if (!t) await sleep(300); }
  ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
  const send = (method, params = {}) => new Promise((r) => { const i = ++n; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const js = async (e) => (await send("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true })).result.result.value;
  const text = () => js("document.body.innerText");
  const phone = (on) => send("Emulation.setDeviceMetricsOverride", on ? { width: 390, height: 844, deviceScaleFactor: 2, mobile: true } : { width: 1200, height: 900, deviceScaleFactor: 1, mobile: false });
  const overflow = () => js("(()=>{const w=document.documentElement.clientWidth;const bad=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.right>w+1&&!e.closest('.scroll')&&getComputedStyle(e).position!=='fixed'}).slice(0,5).map(e=>e.tagName+'.'+e.className+' right='+Math.round(e.getBoundingClientRect().right));const wide=[...document.querySelectorAll('body *')].filter(e=>e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).overflowX==='visible'&&e.clientWidth>0).slice(0,6).map(e=>e.tagName+'.'+e.className+' sw='+e.scrollWidth+' cw='+e.clientWidth);return {scrollWidth:document.documentElement.scrollWidth,clientWidth:w,bad,wide}})()");
  const setIn = (label, v) => js(`(()=>{const l=[...document.querySelectorAll('label')].find(l=>l.textContent.includes(${JSON.stringify(label)}));if(!l)return false;const i=l.querySelector('input,select');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(i,${JSON.stringify(v)});i.dispatchEvent(new Event('input',{bubbles:true}));return true})()`);
  await send("Page.enable");
  const load = async (id, tab = "") => { await send("Page.navigate", { url: "about:blank" }); await sleep(300); await send("Page.navigate", { url: `${base}/#/analysis/${id}${tab}` }); await sleep(5000); };
  const openAll = async () => { for (let i = 0; i < 2; i++) { await js("[...document.querySelectorAll('[role=tabpanel]:not([hidden]) details')].filter((d) => !d.open).forEach((d) => (d.open = true))"); await sleep(700); } };
  const panel = () => js("document.querySelector('[role=tabpanel]:not([hidden])')?.innerText ?? ''");
  for (const [name, id] of [["small", small], ["busy", busy]]) {
    await phone(false);
    await load(id);
    const head = await text();
    check(`${name}: the header says Mainnet and read-only`, head.includes("Public network (Mainnet), read-only"));
    await load(id, "/evidence"); await openAll();
    check(`${name}: the Evidence tab says the contract flow never runs on Mainnet and the Soroban step is Testnet only`, (await panel()).includes("never run on Mainnet") && (await panel()).includes("Testnet only"));
    await load(id, "/sources"); await openAll();
    const tx = await panel();
    check(`${name}: fee and reserve show as fetched from Horizon with source, ledger and time`, /Base fee per operation: 0\.00001 XLM \(fetched from Horizon\)/.test(tx) && /Base reserve: 0\.5 XLM \(fetched from Horizon\)/.test(tx) && tx.includes("Source: https://horizon.stellar.org/ledgers?order=desc&limit=1") && /ledger \d+ closed/.test(tx) && /fetched \d{4}-\d\d-\d\d/.test(tx), tx.slice(tx.indexOf("Base fee"), tx.indexOf("Base fee") + 300));
    if (name === "busy") {
      await load(id, "/coverage"); await openAll();
      const cv = await panel();
      check("busy: the collection status is shown (partial with the page-cap reason when the page cap is reached, otherwise complete)", /Status: (partial|complete)/.test(cv) && (!/Status: partial/.test(cv) || cv.includes("page cap of 50 reached")), cv.slice(0, 200));
    }
    await phone(true); await load(id); await openAll(); await sleep(400);
    const o = await overflow();
    check(`${name}: no horizontal overflow at 390 px`, o.scrollWidth <= o.clientWidth + 1 && o.bad.length === 0, JSON.stringify(o));
    await phone(false);
  }
  console.log(fails.length ? `\n${fails.length} check(s) failed` : "\nall checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
