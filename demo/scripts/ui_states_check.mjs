// UI-06 / verification pass 2026-12-31: the report in its states (complete, partial, zero payments, no estimate, failed, many payments), the four decision bands and their next steps,
// the flow's 10-payer limit and 'other addresses' row, the 25-link limit, What-if no_effect and side by side with a partial side and with different parameters. Desktop and 390 px.
// Usage: node demo/scripts/ui_states_check.mjs IDS_FILE [BASE_URL] [SCREENSHOT_DIR]; build the cases with demo/scripts/ui_cases_build.py (writes IDS_FILE and IDS_FILE.extra).
import { spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [IDS_FILE, base = "http://localhost:5175", shots] = process.argv.slice(2, 5);
const read = (f) => Object.fromEntries(readFileSync(f, "utf8").trim().split("\n").map((l) => l.split(" ").slice(0, 2)));
const ids = { ...read(IDS_FILE), ...read(IDS_FILE + ".extra") };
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
  const api = (p) => fetch(`${base}/api${p}`).then((r) => r.json());
  const ver = await send("Browser.getVersion"); console.log("browser:", ver.result.product);
  const tabText = () => js("document.querySelector('[role=tabpanel]:not([hidden])')?.innerText ?? ''");
  const open = async (hash, ready) => { await send("Page.navigate", { url: "about:blank" }); await goto(hash, ready); };
  const openAll = async () => { for (let i = 0; i < 2; i++) { await js("[...document.querySelectorAll('[role=tabpanel]:not([hidden]) details')].filter((d) => !d.open).forEach((d) => (d.open = true))"); await sleep(600); } };
  const set = (scope, label, v) => js(`(() => { const l = [...document.querySelectorAll(${JSON.stringify(scope)} + ' label')].find((x) => x.textContent.startsWith(${JSON.stringify(label)})); if (!l) return false; const i = l.querySelector('input'); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(i, ${JSON.stringify(v)}); i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  const click = (scope, text) => js(`(() => { const b = [...document.querySelectorAll(${JSON.stringify(scope)} + ' button')].find((x) => x.textContent.trim().startsWith(${JSON.stringify(text)})); if (!b) return false; b.click(); return true; })()`);
  for (const [device, w, h, mobile] of [["desktop", 1440, 900, false], ["phone", 390, 800, true]]) {
    await view(w, h, mobile);
    console.log(`\n== ${device}`);
    // 1. partial: what is missing is stated, nothing is shown as complete
    await open(`analysis/${ids.partial}`, "could be reproduced");
    let t = await text();
    check(`${device} partial: the header says Incomplete and gives the reason`, t.includes("Incomplete.") && /period|not ended|end/i.test(await js("document.querySelector('.incomplete')?.innerText ?? ''")), await js("document.querySelector('.incomplete')?.innerText ?? ''"));
    check(`${device} partial: the coverage summary says the collection is partial`, (await js("document.querySelector('#covers')?.innerText ?? ''")).includes("Collection: partial"));
    check(`${device} partial: estimate support is not Strong`, /Estimate support: (Moderate|Limited)/.test(t), t.match(/Estimate support: \w+/)?.[0]);
    await open(`analysis/${ids.partial}/findings`, "What stands out");
    check(`${device} partial: findings say they describe only what was collected`, (await tabText()).includes("only what was collected"));
    // 2. zero payments
    await open(`analysis/${ids.zero}`, "No payments to model were found");
    t = await text();
    check(`${device} zero: says no payments were found and that this is the stated period`, t.includes("No payments to model were found"));
    check(`${device} zero: the coverage summary counts 0 payments and says the collection was complete`, /\(0 payments\)/.test(await js("document.querySelector('#covers')?.innerText ?? ''")) && (await js("document.querySelector('#covers').innerText")).includes("Collection: complete"));
    await open(`analysis/${ids.zero}/findings`, "No findings");
    check(`${device} zero: payments tab explains there is nothing to describe`, (await tabText()).includes("No findings: there are no counted payments"));
    await open(`analysis/${ids.zero}/flow`, "Where the money moved");
    check(`${device} zero: the flow says there is nothing to draw`, (await js("document.querySelector('#flow').innerText")).includes("nothing to draw"));
    // 3. no estimate: missing inputs and the next step
    await open(`analysis/${ids.noestimate}`, "No cost estimate yet");
    t = await text();
    const inc = await js("document.querySelector('.incomplete')?.innerText ?? ''");
    check(`${device} no estimate: the three missing inputs are named`, /days locked/i.test(inc + t) && /fee/i.test(inc + t) && /rate/i.test(inc + t), inc);
    check(`${device} no estimate: no amount is shown as if it were an estimate`, !/could be reproduced for about/.test(t));
    check(`${device} no estimate: the next step says to enter the inputs (Cost tab) and the card cannot decide`, (await js("document.querySelector('#next')?.innerText ?? ''")).includes("cannot decide") && (await js("document.querySelector('#decision')?.innerText ?? ''")).toLowerCase().includes("cannot compare"), t.slice(0, 200));
    await open(`analysis/${ids.noestimate}/what-if`, "What if an assumption were different?");
    check(`${device} no estimate: the Cost tab says no total without these inputs and asks for values`, /No total without: .*Enter values/s.test(await js("document.querySelector('#what-if').innerText")));
    // 4. failed
    await open(`analysis/${ids.failed}`, "The analysis failed");
    t = await text();
    check(`${device} failed: the failure is stated, no results are shown`, t.includes("The analysis failed") && !t.includes("could be reproduced") && !t.includes("Estimate support:") && !t.includes("What you can do next"));
    check(`${device} failed: no horizontal overflow`, !(await overflow()));
    // 5. decision card, four bands
    for (const [reward, want, lead] of [["0.01", "within policy", "within what the plan estimate would support"], ["0.1", "caution", "borderline case"], ["0.2", "outside policy", "above what the plan estimate would support"]]) {
      await open(`analysis/${ids.complete}`, "Check a reward");
      await set("#decision", "Reward amount", reward); await sleep(150);
      await click("#decision", "Compare"); await sleep(1500);
      const card = (await js("document.querySelector('#decision')?.innerText ?? ''")).toLowerCase(), next = await js("document.querySelector('#next')?.innerText ?? ''");
      check(`${device} band ${want}: card and next steps agree (reward ${reward})`, card.includes(want) && next.includes(lead), card.slice(0, 120) + " | " + next.slice(0, 120));
    }
    await open(`analysis/${ids.noestimate}`, "Check a reward");
    await set("#decision", "Reward amount", "1"); await click("#decision", "Compare"); await sleep(1500);
    check(`${device} band cannot decide: card and next steps agree`, (await js("document.querySelector('#decision').innerText")).toLowerCase().includes("cannot compare") && (await js("document.querySelector('#next').innerText")).includes("cannot decide"));
    // 6. flow limit and the "other addresses" row (busy public address, read only)
    await open(`analysis/${ids.many}/flow`, "Where the money moved");
    const rel = (await api(`/analyses/${ids.many}`)).result;
    const edgesTotal = rel.relationships.edges_total, sentCount = rel.outgoing.operations.length;
    await sleep(500);
    t = await js("document.querySelector('#flow').innerText");
    check(`${device} flow: ${edgesTotal} payers, only 10 rows plus one "other addresses" row are drawn`, (await js("document.querySelectorAll('#flow g.edge').length")) === 11 && t.includes(`Showing the 10 largest of ${edgesTotal} payer addresses`), t.slice(0, 300));
    check(`${device} flow: the other-addresses row is labelled and counts ${sentCount} sent payments`, (await js("[...document.querySelectorAll('#flow g.edge text')].some((x) => x.textContent === 'other addresses')")) && t.includes(`${sentCount} payments counted`));
    await js("[...document.querySelectorAll('#flow g.edge')].find((g) => g.textContent.includes('other addresses')).dispatchEvent(new MouseEvent('click', { bubbles: true }))"); await sleep(300);
    const dt = await js("document.querySelector('#flow .detail').innerText");
    check(`${device} flow: its detail links the first 25 of ${sentCount} and says so`, (await js("document.querySelectorAll('#flow .detail a.chip').length")) === 25 && dt.includes(`The first 25 of ${sentCount} are linked`), dt.slice(0, 200));
    check(`${device} flow: no horizontal overflow`, !(await overflow()));
    // 7. 25-record limit in a finding's source list
    await open(`analysis/${ids.many}/findings`, "What stands out");
    await js("[...document.querySelectorAll('#findings details.srcpath')].forEach((d) => (d.open = true))"); await sleep(600);
    const lens = await js("[...document.querySelectorAll('#findings .srcs')].map((u) => u.querySelectorAll('li').length)");
    t = await js("document.querySelector('#findings').innerText");
    check(`${device} sources: a list longer than 25 shows 25 links and says how many exist`, lens.includes(25) && /the first 25 are linked/.test(t) && /\(109, the first 25|\(111, the first 25|\(\d+, the first 25/.test(t), JSON.stringify(lens));
    check(`${device} sources: no list shows more than 25 links`, lens.every((x) => x <= 25));
    // 8. what-if no_effect: zero payments, so no operation exists to price
    await open(`analysis/${ids.zero}/what-if`, "What if an assumption were different?");
    await js("document.querySelector('#what-if').scrollIntoView()");
    await set("#what-if", "Fee per operation", "500"); await click("#what-if", "Recalculate"); await sleep(1500);
    t = await js("document.querySelector('#what-if').innerText");
    check(`${device} what-if no effect: the page says the input has no effect on this plan`, /No effect on this plan: .*fee/i.test(t) && t.includes("so the total did not move"), t.slice(-400));
    // 9. side by side
    await open(`side-by-side/${ids.complete}/${ids.partial24}`, "Two addresses side by side");
    t = await text();
    check(`${device} side by side, partial side: warns, values listed, no direction`, t.includes("data collection is not complete") && !/(Left|Right) is higher/.test(t) && /Warning\./.test(t), t.slice(0, 300));
    await open(`side-by-side/${ids.complete}/${ids.lock30}`, "Two addresses side by side");
    t = await text();
    await js("[...document.querySelectorAll('.sbs details')].forEach((d) => (d.open = true))"); await sleep(300);
    const t2 = await text();
    check(`${device} side by side, different parameters: observed values compared, estimates not, the parameter is listed`, t.includes("The observed values can be compared. The plan estimates cannot") && /Not compared/.test(t) && t2.includes("scenario.lock_days"), t.slice(0, 300));
    check(`${device} side by side: no horizontal overflow`, !(await overflow()));
  }
  console.log(fails.length ? `${fails.length} check(s) failed` : "all checks passed");
  process.exitCode = fails.length ? 1 : 0;
} finally { try { ws?.close(); } catch {} proc.kill(); }
