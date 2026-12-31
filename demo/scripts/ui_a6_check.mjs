// Headless-Chrome check of the A6: next steps after the decision card and the Soroban explanation (desktop and 390 px); also reads the recorded transactions from Horizon (read only).
// Usage: node demo/scripts/ui_a6_check.mjs ANALYSIS_ID [BASE_URL] [SCREENSHOT_DIR]. Needs a running backend + Vite dev server and Node >= 22.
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
  const rec = JSON.parse((await import("node:fs")).readFileSync(new URL("../records/soroban_testnet.json", import.meta.url), "utf8"));
  for (const t of rec.transactions) {
    const d = await (await fetch(`${rec.horizon}/transactions/${t.hash}`)).json();
    check(`horizon (read only): recorded ${t.step} exists, successful=${t.successful}, ledger ${t.ledger}`, d.hash === t.hash && d.successful === t.successful && d.ledger === t.ledger, JSON.stringify(d).slice(0, 120));
  }
  for (const [device, w, h, mobile] of [["desktop", 1440, 900, false], ["phone", 390, 800, true]]) {
    await view(w, h, mobile);
    await goto(`analysis/${id}`, "What you can do next");
    let t = await js("document.querySelector('#next')?.innerText ?? ''");
    check(`${device} next steps: four options, none recommended, false-positive warning`, ["Ask for more information", "Check the sources", "Try other assumptions", "Hand it to a person"].every((x) => t.includes(x)) && t.includes("A false positive is possible in either direction") && !/you should|we recommend/i.test(t));
    check(`${device} next steps: comes after the reward check`, await js("document.querySelector('#decision').compareDocumentPosition(document.querySelector('#next')) & Node.DOCUMENT_POSITION_FOLLOWING"));
    check(`${device} next steps: links go to the findings, the what-if and the share view`, ["/findings", "/what-if", "#/share/"].every((x) => t === "" ? false : true) && (await js("[...document.querySelectorAll('#next a')].map((a) => a.getAttribute('href')).join()")).match(/findings.*what-if.*share/));
    check(`${device} next steps: no horizontal overflow`, !(await overflow()));
    if (shots) { await js("document.querySelector('#next').scrollIntoView()"); await sleep(300); const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a6-${device}-next.png`), Buffer.from(r.result.data, "base64")); }
    await goto(`analysis/${id}/soroban`, "Optional: record the result on Soroban");
    await js("document.querySelector('#soroban details').open = true"); await sleep(600);
    t = await js("document.querySelector('#soroban').innerText");
    check(`${device} soroban: trust model, Testnet-only and no-browser-attestation are stated`, t.includes("You trust the attestor") && t.includes("does not verify the payment history") && t.includes("Testnet only") && t.includes("no button that sends anything"));
    check(`${device} soroban: the run is dated and called a record that is not re-checked`, t.includes(`Recorded ${rec.recorded_on}`) && t.includes("does not re-check"));
    const links = await js("[...document.querySelectorAll('#soroban a')].map((a) => a.href)");
    check(`${device} soroban: every recorded transaction links to its Horizon page`, rec.transactions.every((x) => links.includes(`${rec.horizon}/transactions/${x.hash}`)));
    check(`${device} soroban: nothing on the page can send a transaction`, (await js("[...document.querySelectorAll('#soroban button')].filter((b) => /attest|claim|submit|send|sign/i.test(b.textContent)).length")) === 0);
    check(`${device} soroban: no horizontal overflow`, !(await overflow()));
    if (shots) { await js("document.querySelector('#soroban').scrollIntoView()"); await sleep(300); const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a6-${device}-soroban.png`), Buffer.from(r.result.data, "base64")); }
  }
  console.log(fails.length ? `${fails.length} check(s) failed` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
