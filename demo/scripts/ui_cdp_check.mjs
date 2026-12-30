// Headless-Chrome check of the result page (UI-07) against a running backend + Vite dev server, via the Chrome DevTools Protocol
// (no extra packages; needs Node >= 22). Usage: node demo/scripts/ui_cdp_check.mjs IDS_FILE [BASE_URL] [SCREENSHOT_DIR]
// IDS_FILE has one "case analysis-id" pair per line for the cases: complete, partial, noestimate, zero.
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const ids = Object.fromEntries(readFileSync(process.argv[2], "utf8").trim().split("\n").map((l) => l.split(" ").slice(0, 2)));
const base = process.argv[3] ?? "http://localhost:5173", shots = process.argv[4];
if (shots) mkdirSync(shots, { recursive: true });
const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = 9333 + Math.floor(Math.random() * 300);
const proc = spawn(chrome, ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "cdp-"))}`, "--no-first-run", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, n = 0; const pending = new Map(); const errors = [];
try {
  let target;
  for (let i = 0; i < 40 && !target; i++) { try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"); } catch {} if (!target) await sleep(300); }
  ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.method === "Runtime.exceptionThrown") errors.push(d.params.exceptionDetails.exception?.description); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
  const send = (method, params = {}) => new Promise((r) => { const i = ++n; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const js = async (expr) => (await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result.result.value;
  await send("Runtime.enable"); await send("Page.enable"); await send("Emulation.setFocusEmulationEnabled", { enabled: true });
  const fails = [];
  const check = (name, ok, extra = "") => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : " — " + extra}`); if (!ok) fails.push(name); };
  const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 500 });
  const open = async (hash) => { await send("Page.navigate", { url: "about:blank" }); await send("Page.navigate", { url: `${base}/#/${hash}` }); await sleep(2200); };
  const shot = async (name, width) => {
    if (!shots) return;
    await size(width, width < 500 ? 844 : 900); await js("scrollTo(0,0)");
    const h = await js("document.documentElement.scrollHeight");
    await size(width, Math.min(h, 7000)); await sleep(400);
    const r = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(join(shots, name), Buffer.from(r.result.data, "base64"));
    await size(width, width < 500 ? 844 : 900);
  };
  // Open every group except "Technical details", then read the visible tab.
  const openAll = async () => { for (let i = 0; i < 2; i++) { await js("[...document.querySelectorAll('[role=tabpanel]:not([hidden]) details')].filter((d) => !d.open && d.querySelector('summary').textContent !== 'Technical details').forEach((d) => (d.open = true))"); await sleep(900); } };
  const visible = () => js("document.querySelector('[role=tabpanel]:not([hidden])').innerText");
  const RAW = /\b[a-z]+_[a-z_]+\b|\b\d[\d,.]* stroops|\(s\)|\(es\)|Helps answer/;
  const CONTRAST = `(()=>{const lum=(c)=>{const [r,g,b]=c.match(/[\\d.]+/g).slice(0,3).map(Number).map((v)=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*r+.7152*g+.0722*b};
    const bg=(e)=>{for(;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(c!=='rgba(0, 0, 0, 0)')return c}return 'rgb(255,255,255)'};
    const bad=[];for(const e of document.querySelectorAll('.report *, nav *')){if(!e.offsetParent||e.disabled||![...e.childNodes].some((c)=>c.nodeType===3&&c.textContent.trim()))continue;
    const s=getComputedStyle(e),a=lum(s.color),b=lum(bg(e)),r=(Math.max(a,b)+.05)/(Math.min(a,b)+.05),large=parseFloat(s.fontSize)>=24||(parseFloat(s.fontSize)>=18.66&&+s.fontWeight>=700);
    if(r<(large?3:4.5))bad.push(e.textContent.slice(0,30)+' '+r.toFixed(2))}return bad})()`;
  const EXPECT = { complete: "would cost about", partial: "Incomplete.", noestimate: "No cost estimate yet", zero: "No payments to imitate were found" };

  for (const [name, id] of Object.entries(ids)) {
    console.log(`\n== ${name}`);
    for (const [width, device] of [[1440, "desktop"], [390, "mobile"]]) {
      await size(width, width < 500 ? 844 : 900);
      for (const tab of ["overview", "payments", "cost", "evidence"]) {
        await open(`analysis/${id}${tab === "overview" ? "" : "/" + tab}`);
        const at = `${device} ${tab}`;
        check(`${at}: tab is selected`, (await js("document.querySelector('[role=tab][aria-selected=true]')?.textContent.toLowerCase()")) === tab);
        if (width === 1440 && tab === "overview") {
          check(`${name}: page says "${EXPECT[name]}"`, (await js("document.body.innerText")).includes(EXPECT[name]));
          const m = await js("({answer: document.querySelector('.answer').getBoundingClientRect().bottom, reward: document.querySelector('.reward')?.getBoundingClientRect().bottom ?? 0, h: document.documentElement.scrollHeight, size: parseFloat(getComputedStyle(document.querySelector('.answer')).fontSize)})");
          check(`${at}: answer and reward check above the fold`, m.answer < 900 && m.reward < 900, JSON.stringify(m));
          check(`${at}: about two screens (${m.h}px)`, m.h <= 2000, String(m.h));
        }
        await shot(`${name}-${device}-${tab}.png`, width);
        await openAll();
        const text = await visible();
        check(`${at}: no raw names, stroops or "(s)"`, !RAW.test(text), (text.match(new RegExp(".{0,50}(" + RAW.source + ").{0,30}", "g")) ?? []).slice(0, 4).join(" | "));
        check(`${at}: no horizontal page scroll`, await js("document.documentElement.scrollWidth <= innerWidth"), await js("document.documentElement.scrollWidth + ' ' + [...document.querySelectorAll('.report *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 1 && !e.closest('.scroll')).slice(0,3).map((e) => e.tagName + '.' + e.className).join()"));
        const bad = await js(CONTRAST);
        check(`${at}: AA contrast`, bad.length === 0, bad.slice(0, 4).join(" | "));
        check(`${at}: at most one ? per section`, await js("[...document.querySelectorAll('[role=tabpanel]:not([hidden]) section')].every((s) => s.querySelectorAll('.gloss-btn').length <= 1)"));
      }
      check(`${device}: tabs on one row`, await js("new Set([...document.querySelectorAll('[role=tab]')].map((t) => t.offsetTop)).size === 1"));
    }
  }

  console.log("\n== behaviour");
  await size(1440, 900);
  const id = ids.complete;
  for (const [alias, tab] of Object.entries({ findings: "payments", signals: "payments", flow: "payments", timeline: "payments", cost: "cost", plans: "cost", player: "cost", "data-quality": "evidence", confidence: "evidence", coverage: "evidence", trace: "evidence", questions: "overview" })) {
    await open(`analysis/${id}/${alias}`);
    const r = await js(`(()=>{const e=document.getElementById(${JSON.stringify(alias)});return {tab:document.querySelector('[role=tab][aria-selected=true]')?.textContent.toLowerCase(), shown: !e || !!e.offsetParent || e.tagName==='SPAN', open: e?.tagName==='DETAILS' ? e.open : true}})()`);
    check(`old link /${alias} opens ${tab}`, r.tab === tab && r.shown && r.open, JSON.stringify(r));
  }
  await open(`analysis/${id}`);
  const key = async (k, code) => { for (const type of ["keyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: k, code: k, windowsVirtualKeyCode: code, text: type === "keyDown" && k === "Enter" ? "\r" : undefined }); await sleep(300); };
  await js("document.getElementById('tab-overview').focus()");
  await key("ArrowRight", 39);
  check("keyboard: arrow moves to the next tab", (await js("location.hash")).endsWith("/payments") && (await js("document.activeElement.id")) === "tab-payments");
  await open(`analysis/${id}/cost`);
  await js("document.querySelector('.term > button').focus()"); await sleep(1200);
  check("term tooltip shows on keyboard focus", await js("!document.querySelector('.term [role=tooltip]').hidden && document.querySelector('.term [role=tooltip]').textContent.length > 10"));
  await key("Escape", 27);
  check("term tooltip closes on Escape", await js("document.querySelector('.term [role=tooltip]').hidden"));
  await js("document.activeElement.blur(); document.querySelector('.term > button').click()"); await sleep(400);
  check("term tooltip opens on click or tap", await js("!document.querySelector('.term [role=tooltip]').hidden"));
  check("an item nobody provided reads Not included", (await visible()).includes("Not included"));
  await open(`analysis/${id}`);
  const setIn = (label, v) => js(`(()=>{const l=[...document.querySelectorAll('.reward label')].find(l=>l.textContent.startsWith(${JSON.stringify(label)}));const i=l.querySelector('input');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(i,${JSON.stringify(v)});i.dispatchEvent(new Event('input',{bubbles:true}));})()`);
  const compare = async (reward, unit, rate) => { await setIn("Reward", reward); await setIn("Unit", unit); await sleep(150); if (rate) await setIn("XLM per 1", rate); await sleep(150); await js("document.querySelector('.reward button').click()"); await sleep(1500); return js("document.querySelector('.decision').innerText"); };
  let t = await compare("500", "XLM");
  check("reward check: a sentence with the multiple", /500 XLM is about [\d,]+ times the estimated cost/.test(t), t);
  t = await compare("5", "USDC", "0.1");
  check("reward check: says when it cannot compare", t.includes("Cannot compare") && t.includes("not a verified market price"), t);
  await open(`analysis/${id}`);
  await js("document.querySelector('.menu summary').click()"); await sleep(200);
  check("More menu holds the evidence download", await js("document.querySelector('.menu').open && document.querySelector('.menu button').textContent === 'Download evidence (JSON)'"));
  check("New analysis appears once", (await js("[...document.querySelectorAll('a,button')].filter((e) => e.textContent.includes('New analysis')).length")) === 1);
  await open(`share/${id}`);
  t = await js("document.querySelector('main').innerText");
  check("share view: no raw names or stroops", !RAW.test(t), (t.match(new RegExp(".{0,40}(" + RAW.source + ")", "g")) ?? []).slice(0, 4).join(" | "));
  check("no uncaught page errors", errors.length === 0, errors.slice(0, 2).join(" | "));
  console.log(fails.length ? `\n${fails.length} check(s) failed` : "\nall checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
