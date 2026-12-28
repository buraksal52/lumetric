// Saves full-page screenshots of the dashboard (headless Chrome via CDP). Usage: node demo/scripts/ui_screens.mjs ANALYSIS_ID [OUT_DIR] [BASE_URL]
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const id = process.argv[2], out = process.argv[3] ?? "demo/screens", base = process.argv[4] ?? "http://localhost:5173";
mkdirSync(out, { recursive: true });
const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = 9700 + Math.floor(Math.random() * 200);
const proc = spawn(chrome, ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "cdp-"))}`, "--no-first-run", "--window-size=1200,900", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, n = 0; const pending = new Map();
try {
  let target;
  for (let i = 0; i < 40 && !target; i++) { try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"); } catch {} if (!target) await sleep(300); }
  ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
  const send = (method, params = {}) => new Promise((r) => { const i = ++n; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await send("Page.enable");
  const shot = async (name, hash, wait) => {
    await send("Page.navigate", { url: `${base}/#/${hash}` }); await sleep(wait);
    await send("Emulation.setDeviceMetricsOverride", { width: 1200, height: 900, deviceScaleFactor: 1, mobile: false });
    const h = (await send("Runtime.evaluate", { expression: "document.documentElement.scrollHeight", returnByValue: true })).result.result.value;
    await send("Emulation.setDeviceMetricsOverride", { width: 1200, height: Math.min(h, 9000), deviceScaleFactor: 1, mobile: false });
    await sleep(800);
    const r = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(join(out, name), Buffer.from(r.result.data, "base64")); console.log("saved", name, `${h}px tall`);
  };
  await shot("01-new-analysis.png", "", 3000);
  await shot("02-report.png", `analysis/${id}`, 9000);
  await shot("03-history.png", "history", 3000);
} finally { try { ws?.close(); } catch {} proc.kill(); }
