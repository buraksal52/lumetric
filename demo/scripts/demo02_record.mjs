// DEMO-02 screen recording: captures frames of both synthetic reports (headless Chrome via CDP); demo02_gif.py joins them into a GIF.
// Usage: node demo/scripts/demo02_record.mjs A_ID B_ID FRAMES_DIR [BASE_URL]
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const [A, B, out, base = "http://localhost:5173"] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", port = 9500 + Math.floor(Math.random() * 200);
const proc = spawn(chrome, ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "cdp-"))}`, "--no-first-run", "--window-size=1200,820", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, n = 0; const pending = new Map();
try {
  let target;
  for (let i = 0; i < 40 && !target; i++) { try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"); } catch {} if (!target) await sleep(300); }
  ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
  const send = (method, params = {}) => new Promise((r) => { const i = ++n; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const js = async (e) => (await send("Runtime.evaluate", { expression: e, returnByValue: true })).result.result.value;
  await send("Page.enable"); await send("Emulation.setDeviceMetricsOverride", { width: 1200, height: 820, deviceScaleFactor: 1, mobile: false });
  let k = 0;
  for (const [tag, id] of [["a", A], ["b", B]]) {
    await send("Page.navigate", { url: "about:blank" }); await sleep(300);
    await send("Page.navigate", { url: `${base}/#/analysis/${id}` }); await sleep(7000);
    await js("document.querySelectorAll('section.fold details').forEach((d) => (d.open = true))"); await sleep(500);
    for (const y of [0, 520, 1100, 1900]) {
      await js(`window.scrollTo(0, ${y})`); await sleep(500);
      const r = await send("Page.captureScreenshot", { format: "png" });
      writeFileSync(join(out, `${String(++k).padStart(2, "0")}_${tag}.png`), Buffer.from(r.result.data, "base64"));
    }
  }
  console.log("frames:", k);
} finally { try { ws?.close(); } catch {} proc.kill(); }
