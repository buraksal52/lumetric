// HARD-05: fills and submits the analysis form through the page (headless Chrome, DevTools Protocol), waits for the report,
// then measures horizontal overflow at a 390 px phone width on the form and the report.
// Usage: node demo/scripts/ui_form_check.mjs TARGET FROM_LOCAL UNTIL_LOCAL [BASE_URL]   e.g. ... GB6A… 2026-12-27T22:00 2026-12-27T22:50
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [target, from, until] = process.argv.slice(2, 5), base = process.argv[5] ?? "http://localhost:5173";
const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = 9400 + Math.floor(Math.random() * 300);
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
  const overflow = () => js("(()=>{const w=document.documentElement.clientWidth;const bad=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>w+1&&!e.closest('.scroll')}).slice(0,5).map(e=>e.tagName+'.'+e.className+' right='+Math.round(e.getBoundingClientRect().right));return {scrollWidth:document.documentElement.scrollWidth,clientWidth:w,bad}})()");
  const setVal = (label, v) => js(`(()=>{const l=[...document.querySelectorAll('label')].find(l=>l.textContent.trim().startsWith(${JSON.stringify(label)}));if(!l)return false;const i=l.querySelector('input,select');Object.getOwnPropertyDescriptor(i.tagName==='SELECT'?HTMLSelectElement.prototype:HTMLInputElement.prototype,'value').set.call(i,${JSON.stringify(v)});i.dispatchEvent(new Event(i.tagName==='SELECT'?'change':'input',{bubbles:true}));return true})()`);

  await send("Page.enable"); await phone(false);
  await send("Page.navigate", { url: `${base}/#/` }); await sleep(2500);
  check("form filled", (await setVal("Target address", target)) && (await setVal("From (UTC)", from)) && (await setVal("Until (UTC", until)));
  await js(`[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Fill example values')).click()`);
  await sleep(300);
  check("submit", await js(`(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Run analysis'));if(!b||b.disabled)return false;b.click();return true})()`));
  let ok = false;
  for (let i = 0; i < 60 && !ok; i++) { await sleep(500); ok = (await js("location.hash")).startsWith("#/analysis/") && (await text()).includes("What the collection reached"); }
  const hash = await js("location.hash");
  check("report reached after submit", ok, hash);
  const rep = await text();
  check("report shows the typed target and a result", rep.includes(target.slice(0, 8)) && /Scenario estimate/i.test(rep));
  console.log("analysis:", hash);

  await phone(true);
  await send("Page.navigate", { url: `${base}/#/` }); await sleep(2500);
  let o = await overflow(); check("phone width: form has no horizontal overflow", o.scrollWidth <= o.clientWidth + 1, JSON.stringify(o));
  await send("Page.navigate", { url: `${base}/${hash}` }); await sleep(1000);
  await send("Page.reload"); await sleep(9000);
  o = await overflow(); console.log("report metrics", JSON.stringify(o)); check("phone width: report has no horizontal overflow", o.scrollWidth <= o.clientWidth + 1, JSON.stringify(o));
  console.log(fails.length ? `\n${fails.length} check(s) failed` : "\nall checks passed"); process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
