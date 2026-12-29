// Headless-Chrome check of the dashboard panels against a running backend + Vite dev server, via the Chrome DevTools Protocol
// (no extra packages; needs Node >= 22 for the global WebSocket). Usage: node demo/scripts/ui_cdp_check.mjs ANALYSIS_ID [BASE_URL]
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const id = process.argv[2], base = process.argv[3] ?? "http://localhost:5173";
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
  const errors = [];
  await send("Runtime.enable"); await send("Page.enable");
  await send("Page.navigate", { url: `${base}/#/analysis/${id}` });
  for (let i = 0; i < 40; i++) { await sleep(500); if ((await text()).includes("What the collection reached")) break; }
  await sleep(2500);
  let t = await text();
  check("report page loaded with data", t.includes("Where the money moved") && t.includes("3") );
  // UI-06: layout. Decision card, findings and confidence first; details below, only decision-relevant ones open by default.
  const layout = await js(`(()=>{try{const top=(id)=>document.getElementById(id)?.getBoundingClientRect().top+scrollY;
    const open=Object.fromEntries([...document.querySelectorAll('section.fold')].map((s)=>[s.id,s.querySelector('details').open]));
    const asks=[...document.querySelectorAll('section.fold summary .asks, #decision .asks, #findings .asks, #confidence .asks')].map((e)=>e.innerText);
    return {order:[top('decision'),top('findings'),top('confidence'),top('data-quality')], open, asks, grant:!!document.getElementById('grant')}}catch(e){return {err:String(e)}}})()`);
  if (layout.err) console.log(layout.err);
  check("order: decision card, findings, confidence, then details", layout.order.every((v, i, a) => i === 0 || v > a[i - 1]), JSON.stringify(layout.order));
  const openIds = Object.entries(layout.open).filter(([, v]) => v).map(([k]) => k).sort().join(",");
  check("only the decision-relevant details start open", openIds === "cost,data-quality" && Object.keys(layout.open).length >= 8, openIds);
  check("every panel states the question it informs", layout.asks.length === 3 + Object.keys(layout.open).length && layout.asks.every((a) => /Helps answer: .*\?( \([^)]*\))?$/.test(a)), JSON.stringify(layout.asks.filter((a) => !/\?$/.test(a))));
  check("the duplicate client-side grant panel is gone", layout.grant === false);
  await js("document.querySelectorAll('section.fold details').forEach((d) => (d.open = true))");
  await sleep(600);
  t = await text();
  check("jump chip opens a collapsed detail", await (async () => { await js("document.querySelectorAll('section.fold details').forEach((d) => (d.open = false))"); await js("[...document.querySelectorAll('.jump .chip')].find((b) => b.textContent === 'Trace').click()"); await sleep(300); return js("document.querySelector('#trace details').open"); })());
  await js("document.querySelectorAll('section.fold details').forEach((d) => (d.open = true))");
  await sleep(500);
  t = await text();
  check("coverage panel", t.includes("What the collection reached") && t.includes("Ledger range: 6477592") && t.includes("Period ended when collected: yes"));
  check("trace panel", t.includes("How the total is built") && t.includes("All steps are hypothetical") && t.includes("300 stroops over 3 of 3 transactions"), "");
  // REPORT-03: every "?" button opens a glossary panel with all four parts and no missing entry
  const nHelp = await js("document.querySelectorAll('.gloss-btn').length");
  check("glossary buttons present", nHelp >= 10, String(nHelp));
  await js("document.querySelectorAll('.gloss-btn').forEach((b) => b.click())");
  await sleep(1500);
  const panels = await js("[...document.querySelectorAll('.gloss-panel')].map((p) => p.textContent)");
  check("every ? opened a panel", panels.length === nHelp, `${panels.length}/${nHelp}`);
  check("panels show a plain sentence, why it matters, a Details toggle, a link to all definitions and a version", panels.every((p) => ["Why it matters.", "Details", "See all definitions", "Glossary v"].every((x) => p.includes(x))));
  await js("document.querySelectorAll('.gloss-more').forEach((b) => b.click())");
  await sleep(300);
  const detailed = await js("[...document.querySelectorAll('.gloss-panel')].map((p) => p.textContent)");
  check("Details opens measures, calculated, read and does-not-mean", detailed.every((p) => ["Measures.", "Calculated.", "How to read it.", "It does not mean."].every((x) => p.includes(x))));
  check("no panel reports a missing entry", !panels.some((p) => p.includes("No glossary entry")));
  await js("document.querySelectorAll('.gloss-btn[aria-expanded=true]').forEach((b) => b.click())");
  await sleep(200);
  check("panels close again", (await js("document.querySelectorAll('.gloss-panel').length")) === 0);
  t = await text();
  // REPORT-05: key findings
  const ftext = await js("document.getElementById('findings')?.innerText ?? ''");
  check("key findings panel lists neutral findings with their evidence", ftext.includes("Key findings") && ftext.includes("Based on: ") && ftext.includes("not necessarily a person") && ftext.includes("Findings version 2.0"), ftext.slice(0, 200));
  // FIND-01: signal strip, categories
  const strip = await js("document.querySelector('.signal-strip')?.innerText ?? ''");
  check("signal strip shows neutral states only", strip.includes("Signals at a glance") && /present|not seen|cannot be determined/i.test(strip) && !/suspicious|fake|sybil|wash|scam|cheat|fraud/i.test(strip), strip.slice(0, 200));
  check("signal strip chips use no filled colour class", (await js("document.querySelectorAll('.signal-chip.red, .signal-chip.green, .signal-chip.warn, .signal-chip.bad').length")) === 0);
  const og = await js("document.querySelector('.outgoing')?.textContent ?? ''");
  check("outgoing panel: observed payments sent by the target, with the assumed-steps note", og.includes("Payments sent by the target (observed)") && ((og.includes("Returned share") && og.includes("Net remaining volume") && og.includes("assumptions")) || og.includes("unknown, not zero")), og.slice(0, 200));
  check("outgoing panel wording has no accusation", !/suspicious|fake|sybil|wash|scam|cheat|fraud/i.test(og));
  check("findings are grouped by category headings", (await js("document.querySelectorAll('#findings h3').length")) >= 1);
  check("findings: at least three items, flag rule shown, no accusation wording", (await js("document.querySelectorAll('#findings .findings li').length")) >= 3 && ftext.includes("Flagged at: largest payer") && !/suspicious|fake|sybil|wash|scam|cheat/i.test(ftext));
  // MODEL-08: example attacker profiles (inside the cost detail) and the account-acquisition parameter in the what-if form
  const costText = await js("document.getElementById('cost')?.innerText ?? ''");
  check("profiles: low, base and high rows, labelled as examples, with the reward-size statement", ["Low-cost actor", "Base actor", "High-cost actor", "not market data", "reward size, not the fee level"].every((x) => costText.includes(x)), costText.slice(-400));
  check("what-if form has the cost-per-payer-account parameter", costText.includes("Cost per payer account (stroops)"));
  // REPORT-06: confidence label
  const ctext = await js("document.getElementById('confidence')?.innerText ?? ''");
  check("confidence panel shows a label, reasons and the not-fraud statement", /(high|medium|low) confidence/i.test(ctext) && ctext.includes("not the probability of fraud") && ctext.includes("Rules version 1.1"), ctext.slice(0, 200));
  // REPORT-04: decision card through the real form (analysis estimate is 0.0010132 XLM)
  const setIn = (label, v) => js(`(()=>{const l=[...document.querySelectorAll('label')].find(l=>l.textContent.includes(${JSON.stringify(label)}));if(!l)return false;const i=l.querySelector('input,select');Object.getOwnPropertyDescriptor(i.tagName==='SELECT'?HTMLSelectElement.prototype:HTMLInputElement.prototype,'value').set.call(i,${JSON.stringify(v)});i.dispatchEvent(new Event(i.tagName==='SELECT'?'change':'input',{bubbles:true}));return true})()`);
  const decide = async (reward, unit = "XLM", rate = null) => {
    await setIn("Reward or incentive amount", reward); await setIn("Its unit", unit);
    if (rate !== null) { await sleep(150); await setIn("XLM per 1", rate); }
    await sleep(150);
    await js("[...document.querySelectorAll('.decision-form button, form.grid button')].find((b) => b.textContent.startsWith('Compare') && !b.textContent.includes('plans')).click()");
    await sleep(1200);
    return js("document.querySelector('.decision')?.innerText ?? ''");
  };
  let dtext = await decide("0.001");
  check("decision card: within policy at ratio 101.32%", /within policy/i.test(dtext) && dtext.includes("101.32%") && dtext.includes("not a fraud verdict"), dtext.slice(0, 160));
  check("decision card: net margin wording and ceiling", dtext.includes("not a certain profit") && dtext.includes("Supported reward ceiling"));
  dtext = await decide("0.1");
  check("decision card: outside policy for a large reward", /outside policy/i.test(dtext) && dtext.includes("1.01%"), dtext.slice(0, 160));
  dtext = await decide("5", "USDC", "0.1");
  check("decision card: cannot decide for a hand-entered rate, no band metrics", /cannot decide/i.test(dtext) && !dtext.includes("Estimate ÷ reward") && dtext.includes("not a verified market price"), dtext.slice(0, 200));
  check("cannot-decide band has no filled colour class", await js("document.querySelector('.decision .band')?.className === 'band cannot_decide'"));
  await setIn("Its unit", "XLM");
  await js("1");
  check("player first step", t.includes("Step 1 of 4") && t.includes("hypothetical"));
  // click Next three times, then check the last step and the disabled Next
  const click = (label) => js(`(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.includes(${JSON.stringify(label)}));if(!b||b.disabled)return false;b.click();return true})()`);
  check("Previous disabled on step 1", (await js(`[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Previous')).disabled`)) === true);
  for (let i = 0; i < 3; i++) { check(`next click ${i + 1}`, await click("Next")); await sleep(150); }
  t = await text();
  check("player last step", t.includes("Step 4 of 4") && t.includes("Operations so far: 10 of 10"));
  check("Next disabled on last step", (await js(`[...document.querySelectorAll('button')].find(b=>b.textContent.includes('Next')).disabled`)) === true);
  // plan comparison: fill the form through the real UI
  const setVal = (label, v) => js(`(()=>{const l=[...document.querySelectorAll('label')].find(l=>l.textContent.includes(${JSON.stringify(label)}));const i=l.querySelector('input,select');const proto=i.tagName==='SELECT'?HTMLSelectElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,'value').set.call(i,${JSON.stringify(v)});i.dispatchEvent(new Event(i.tagName==='SELECT'?'change':'input',{bubbles:true}));return true})()`);
  await setVal("Sponsor available", "yes"); await setVal("Base reserve", "5000000"); await setVal("Lock days", "1");
  await sleep(200);
  check("compare click", await click("Compare plans"));
  for (let i = 0; i < 20; i++) { await sleep(500); if ((await text()).includes("Lowest estimate among")) break; }
  t = await text();
  check("comparison table", t.includes("controlled_target") && t.includes("new_account") && t.includes("third_party_target") && t.includes("Lowest estimate among the compared plans only"));
  check("sponsored row not ranked", t.includes("sponsored_fee not compared") && t.includes("not a total cost"));
  check("no accusation wording", !/fraud confirmed|is fake/i.test(t));
  t = await text();
  check("testnet validation panel lists references and limits", /inside the tested conditions/i.test(t) && t.includes("Not covered:") && t.includes("20 transaction references") && t.includes("Expected 20 operations and 2000 stroops"), t.slice(t.indexOf("TESTNET VALIDATION"), t.indexOf("TESTNET VALIDATION") + 300));
  console.log(fails.length ? `\n${fails.length} check(s) failed` : "\nall checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
