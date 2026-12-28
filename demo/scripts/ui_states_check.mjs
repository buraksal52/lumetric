// UI-06: the report in its four states (complete, partial, missing inputs, failed) at desktop and 390 px width, headless Chrome via CDP.
// Usage: node demo/scripts/ui_states_check.mjs COMPLETE_ID PARTIAL_ID MISSING_ID FAILED_ID [BASE_URL]
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [complete, partial, missing, failed] = process.argv.slice(2, 6), base = process.argv[6] ?? "http://localhost:5173";
if (!failed) { console.error("usage: ui_states_check.mjs COMPLETE PARTIAL MISSING FAILED [BASE_URL]"); process.exit(2); }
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
  const openAll = () => js("document.querySelectorAll('section.fold details').forEach((d) => (d.open = true))");
  const setIn = (label, v) => js(`(()=>{const l=[...document.querySelectorAll('label')].find(l=>l.textContent.includes(${JSON.stringify(label)}));if(!l)return false;const i=l.querySelector('input,select');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(i,${JSON.stringify(v)});i.dispatchEvent(new Event('input',{bubbles:true}));return true})()`);
  const errors = [];
  await send("Page.enable"); await send("Runtime.enable");
  const load = async (id, wait) => { await send("Page.navigate", { url: "about:blank" }); await sleep(300); await send("Page.navigate", { url: `${base}/#/analysis/${id}` }); await sleep(wait); };
  const decide = async (reward) => {
    await setIn("Reward or incentive amount", reward); await setIn("Its unit", "XLM"); await sleep(150);
    await js("[...document.querySelectorAll('form.grid button')].find((b) => b.textContent.startsWith('Compare') && !b.textContent.includes('plans')).click()");
    await sleep(1200);
    return js("document.querySelector('#decision .decision')?.innerText ?? ''");
  };
  const label = () => js("document.querySelector('#confidence .conf')?.innerText ?? ''");

  for (const [name, id] of [["complete", complete], ["partial", partial], ["missing inputs", missing]]) {
    await phone(false); await load(id, 6000);
    let tx = await text();
    check(`${name}: decision card, findings and confidence render`, tx.includes("Reward against the estimate") && tx.includes("Key findings") && tx.includes("How well the estimate is supported"));
    const lab = (await label()).toLowerCase();
    const card = await decide("0.001");
    if (name === "complete") {
      check("complete: confidence is Medium or High and the card decides", /(medium|high) confidence/.test(lab) && /within policy|caution|outside policy/i.test(card), `${lab} | ${card.slice(0, 80)}`);
    } else if (name === "partial") {
      check("partial: confidence is not High, card cannot decide", /(medium|low) confidence/.test(lab) && /cannot decide/i.test(card) && /not complete|partial/i.test(card), `${lab} | ${card.slice(0, 120)}`);
      check("partial: findings carry the coverage note", (await js("document.getElementById('findings').innerText")).includes("only what was collected"));
    } else {
      check("missing inputs: confidence is Low, card cannot decide, no invented total", /low confidence/.test(lab) && /cannot decide/i.test(card) && /estimate is missing/i.test(card), `${lab} | ${card.slice(0, 120)}`);
      check("missing inputs: the report says the total is not reported", /No total: missing|not reported/.test(await (async () => { await openAll(); await sleep(300); return text(); })()));
    }
    await phone(true); await sleep(500); await openAll(); await sleep(800);
    const o = await overflow();
    check(`${name}: no horizontal overflow at 390 px (details open)`, o.scrollWidth <= o.clientWidth + 1 && o.bad.length === 0, JSON.stringify(o));
    await phone(false);
  }
  // failed: only the failure is shown; no result panels that could be read as real
  await load(failed, 4000);
  const ft = await text();
  check("failed: the failure is stated and no decision, findings, confidence or cost panels are shown", ft.includes("The analysis failed") && !ft.includes("Reward against the estimate") && !ft.includes("Key findings") && !ft.includes("How well the estimate is supported") && !ft.includes("What imitating it would cost"), ft.slice(0, 200));
  await phone(true); await sleep(500);
  const of = await overflow();
  check("failed: no horizontal overflow at 390 px", of.scrollWidth <= of.clientWidth + 1 && of.bad.length === 0, JSON.stringify(of));
  console.log(fails.length ? `\n${fails.length} check(s) failed` : "\nall checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
