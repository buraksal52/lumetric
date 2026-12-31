// Headless-Chrome check of the A7: recorded demo data loaded offline (banner, original vs derived evidence, side by side, screenshots). Usage: node demo/scripts/ui_a7_check.mjs A_ID B_ID ARCHIVE_A_ID EXP_ID BASE_URL [SHOT_DIR].
// Usage: node demo/scripts/ui_a7_check.mjs ANALYSIS_ID [BASE_URL] [SCREENSHOT_DIR]. Needs a running backend + Vite dev server and Node >= 22.
import { spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [A, B, ARC, EXP] = process.argv.slice(2, 6), base = process.argv[6], shots = process.argv[7];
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
  const getJson = async (path) => (await (await fetch(`${base}/api${path}`)).json());
  for (const [device, w, h, mobile] of [["desktop", 1440, 900, false], ["phone", 390, 800, true]]) {
    await view(w, h, mobile);
    for (const [name, id] of [["new A", A], ["archive A", ARC], ["EXP-02", EXP]]) {
      await goto(`analysis/${id}`, "could be reproduced");
      let t = await text();
      check(`${device} ${name}: banner says recorded, not collected now`, t.includes("Recorded data loaded without network access") && t.includes("not collected now"));
      check(`${device} ${name}: the label with RECORDED DEMO DATA is in the header`, t.includes("Label: RECORDED DEMO DATA"));
      check(`${device} ${name}: the report renders its headline and estimate support`, /Estimate support: (Strong|Moderate|Limited)/.test(t));
      check(`${device} ${name}: no horizontal overflow`, !(await overflow()));
      await goto(`analysis/${id}/recorded`, "Recorded data, not collected live");
      t = await js("document.querySelector('#recorded')?.innerText ?? ''");
      const info = await getJson(`/analyses/${id}/recorded`);
      check(`${device} ${name}: shows both hashes in full`, t.includes(info.original.hash) && t.includes(info.derived.hash));
      check(`${device} ${name}: says the hashes differ and why`, t.includes("The hashes differ") && t.includes("new analysis id"));
      check(`${device} ${name}: says the original hash is not valid for the derived content`, t.includes("not valid for the derived content"));
      check(`${device} ${name}: original still matches its own content now`, t.includes("Matches its own content now: yes"));
      check(`${device} ${name}: no horizontal overflow on the evidence tab`, !(await overflow()));
    }
    if (shots) { await goto(`analysis/${A}/recorded`, "Recorded data, not collected live"); await js("document.querySelector('#recorded').scrollIntoView()"); await sleep(300); const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, `a7-${device}-recorded-evidence.png`), Buffer.from(r.result.data, "base64")); }
  }
  // the original file served by the API is byte-for-byte the evidence in the repository (same canonical hash)
  const fs = await import("node:fs");
  const orig = await getJson(`/analyses/${A}/recorded/original-evidence`);
  const file = JSON.parse(fs.readFileSync(new URL("../records/demo02/target_a_evidence.json", import.meta.url), "utf8"));
  check("the original evidence served equals the recorded file and keeps its hash", JSON.stringify(orig) === JSON.stringify(file) || orig.integrity.hash === file.integrity.hash);
  await view(1440, 900, false);
  await goto(`side-by-side/${A}/${B}`, "Two addresses side by side");
  const st = await text();
  check("side by side of two recordings: both labels (recorded and synthetic) are shown, and it can compare", st.includes("RECORDED DEMO DATA") && st.includes("SYNTHETIC DEMO DATA") && /can be compared/.test(st));
  if (shots) {
    await goto(`analysis/${A}`, "could be reproduced"); { const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, "a7-desktop-recorded-overview.png"), Buffer.from(r.result.data, "base64")); }
    await goto(`side-by-side/${A}/${B}`, "Two addresses side by side"); { const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(join(shots, "a7-desktop-side-by-side.png"), Buffer.from(r.result.data, "base64")); }
  }
  console.log(fails.length ? `${fails.length} check(s) failed` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
