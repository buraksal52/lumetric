// REPORT-07: the shareable view for a complete and a partial analysis (headless Chrome via CDP), desktop and 390 px.
// Usage: node demo/scripts/ui_share_check.mjs COMPLETE_ID PARTIAL_ID [BASE_URL]
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const [complete, partial, base = "http://localhost:5173"] = process.argv.slice(2);
if (!partial) { console.error("usage: ui_share_check.mjs COMPLETE PARTIAL [BASE_URL]"); process.exit(2); }
const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", port = 9300 + Math.floor(Math.random() * 200);
const proc = spawn(chrome, ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "cdp-"))}`, "--no-first-run", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, n = 0, fails = 0; const pending = new Map();
const check = (name, ok, extra = "") => { console.log(ok ? "ok  " : "FAIL", name, ok ? "" : extra); if (!ok) fails++; };
try {
  let target;
  for (let i = 0; i < 40 && !target; i++) { try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"); } catch {} if (!target) await sleep(300); }
  ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
  const send = (method, params = {}) => new Promise((r) => { const i = ++n; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const js = async (e) => (await send("Runtime.evaluate", { expression: e, returnByValue: true })).result.result.value;
  await send("Page.enable");
  const phone = (on) => send("Emulation.setDeviceMetricsOverride", on ? { width: 390, height: 800, deviceScaleFactor: 2, mobile: true } : { width: 1200, height: 900, deviceScaleFactor: 1, mobile: false });
  for (const [name, id] of [["complete", complete], ["partial", partial]]) {
    await phone(false); await send("Page.navigate", { url: "about:blank" }); await sleep(300);
    await send("Page.navigate", { url: `${base}/#/share/${id}` }); await sleep(3500);
    const t = await js("document.body.innerText");
    check(`${name}: header, evidence hash and the hash disclaimer`, t.includes("Lumetric report") && /sha256: [0-9a-f]{64}/.test(t) && t.includes("does not prove the data is correct or complete"), t.slice(0, 300));
    check(`${name}: limitations and no-verdict statement`, t.includes("Limitations") && t.includes("nothing here is a fraud verdict") && t.includes("not a proven minimum"));
    check(`${name}: access rules stated`, t.includes("applies no extra permission") && t.includes("No public link is created"));
    check(`${name}: no form controls or edit actions`, (await js("document.querySelectorAll('input,select,textarea').length")) === 0);
    if (name === "partial") check("partial: status and reason shown", /status partial/i.test(t) && /This analysis is partial/.test(t), t.slice(0, 400));
    else check("complete: observed, estimate, findings and estimate support", t.includes("Observed") && t.includes("Scenario estimate") && t.includes("Key findings") && /Estimate support: (Strong|Moderate|Limited)/.test(t));
    await phone(true); await sleep(500);
    const o = await js("(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }))()");
    check(`${name}: no horizontal overflow at 390 px`, o.sw <= o.cw + 1, JSON.stringify(o));
  }
} finally { try { ws?.close(); } catch {} proc.kill(); }
console.log(fails ? `\n${fails} check(s) failed` : "\nall checks passed"); process.exit(fails ? 1 : 0);
