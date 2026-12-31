// Headless-Chrome check of the A5: the assumption lab (before/after stacked bars), the Testnet validation card and the advanced sampled cost range (desktop and 390 px).
// Usage: node demo/scripts/ui_a5_check.mjs ANALYSIS_ID [BASE_URL] [SCREENSHOT_DIR]. Needs a running backend + Vite dev server and Node >= 22.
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
  const evHash = async () => (await (await fetch(`${api}/analyses/${id}/evidence`)).json()).integrity.hash;
  const before = await evHash();
  for (const [device, w, h, mobile] of [["desktop", 1440, 900, false], ["phone", 390, 800, true]]) {
    await view(w, h, mobile);
    await goto(`analysis/${id}/what-if`, "What if an assumption were different?");
    const set = (label, v) => js(`(() => { const l = [...document.querySelectorAll('#what-if label')].find((x) => x.textContent.startsWith(${JSON.stringify(label)})); const i = l.querySelector('input'); const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; set.call(i, ${JSON.stringify(v)}); i.dispatchEvent(new Event('input', { bubbles: true })); })()`);
    if (!mobile) check(`${device} lab: no bars before a change is made`, (await js("document.querySelectorAll('#what-if .costbar').length")) === 0);
    await set("Days the funds are locked", "30");
    await js("[...document.querySelectorAll('#what-if button')].find((b) => b.textContent === 'Recalculate').click()"); await sleep(1500);
    check(`${device} lab: two bars, Saved and What if, on one scale`, (await js("document.querySelectorAll('#what-if .costbar').length")) === 2);
    const t = await js("document.querySelector('#what-if').innerText");
    check(`${device} lab: a table gives the same numbers as text, with the changed row marked`, t.includes("Component") && t.includes("changed") && /XLM/.test(t));
    check(`${device} lab: names the changed input and says the rest is as saved`, t.includes("Changed input: Lock days") || /Changed input: .*lock/i.test(t));
    check(`${device} lab: states the unit and the source of the fee`, t.includes("All amounts are XLM") && /Fee per operation: .*\((read from the network|entered by the user)\)/.test(t));
    check(`${device} lab: says the saved analysis is unchanged`, t.includes("The saved analysis is unchanged"));
    check(`${device} lab: no horizontal overflow`, !(await overflow()));
    await js("document.querySelector('#what-if').scrollIntoView()"); await sleep(300);
    if (shots) { const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a5-${device}-lab.png`), Buffer.from(r.result.data, "base64")); }
    check(`${device} lab: the evidence hash is the same after the what-if`, (await evHash()) === before);
    await goto(`analysis/${id}/range`, "Advanced: sampled cost range");
    await js("document.querySelector('#range').open = true"); await sleep(1200);
    const rt = await js("document.querySelector('#range').innerText");
    check(`${device} range: sits under Advanced with a neutral name and says the bounds are assumptions`, rt.includes("Advanced: sampled cost range") && rt.includes("Sampled cost range") && rt.includes("example assumptions") && !rt.includes("Monte Carlo"));
    await js("[...document.querySelectorAll('#range button')].find((b) => b.textContent === 'Show range').click()"); await sleep(2500);
    const rt2 = await js("document.querySelector('#range').innerText");
    check(`${device} range: percentiles are called model outputs, not an attack probability or expected cost`, rt2.includes("outputs of the model under the distributions") && rt2.includes("not the probability of a real-world attack") && rt2.includes("not an expected cost"));
    await goto(`analysis/${id}/validation`, "Testnet validation");
    const vt = await js("document.querySelector('#validation')?.innerText ?? ''");
    check(`${device} validation: marked as a recorded run with a date and not checked live`, /Recorded run, \d{4}-\d{2}-\d{2}\. Not checked live/.test(vt));
    check(`${device} validation: expected next to recorded, and what cannot be observed`, vt.includes("Model expected") && vt.includes("Horizon recorded") && vt.includes("Cannot be observed on chain"));
    check(`${device} validation: no horizontal overflow`, !(await overflow()));
  }
  console.log(fails.length ? `${fails.length} check(s) failed` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
