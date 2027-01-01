import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import type { Analysis, Confidence, Question } from "../api/client";
import { confidenceReason, count, label, plain, roundXlm, supportOf, times, xlm } from "../copy";
import { units } from "../format";
import { useTween } from "../components/motion";
import { missingItems } from "./missing";
import { unitOf } from "./scene";
import type { Step } from "./story";

const Arrow = () => (
  <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M8 2v11M3.5 8.5 8 13l4.5-4.5" /></svg>
);

const NEXT = { time: "When they arrived", creator: "Who sent them", share: "How much each one sent", none: "What we checked", reward: "Compare your reward", end: "What to ask first" } as const;
export type Chapter = Step | { kind: "answer" } | { kind: "reward" } | { kind: "end" };

export const PAYER_CHOICES = [{ stroops: 0, text: "already exist" }, { stroops: 10_000_000, text: "cost 1 XLM each" }, { stroops: 100_000_000, text: "cost 10 XLM each" }];
export const REWARD_DEFAULT = 100;

const toSlider = (v: number) => Math.log10(Math.max(1, Math.min(10000, v))) * 25;

function Next({ chapters, i, soft }: { chapters: Chapter[]; i: number; soft?: boolean }) {
  const next = chapters[i + 1];
  if (!next || next.kind === "answer") return null;
  const go = () => {
    const el = document.getElementById(`chap-${next.kind}`);
    if (!el) return;
    const stage = document.querySelector<HTMLElement>(".stage");
    const offset = window.innerWidth <= 860 ? (stage?.offsetHeight ?? 0) + 54 : 54 + Math.max(0, (window.innerHeight - 54 - el.offsetHeight) / 2);
    window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - offset, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    const h = el.querySelector<HTMLElement>("h2");
    if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); }
  };
  const text = i === 0 && next.kind !== "reward" && next.kind !== "end" ? "What looks unusual" : NEXT[next.kind];
  return <button type="button" className={`btn ${soft ? "soft" : ""}`} onClick={go}>{text} <Arrow /></button>;
}

export function Story({ rec, chapters, current, cost, choice, onChoice, confidence, questions, reward, rewardSet, onReward, onHop, onAgain }: {
  rec: Analysis; chapters: Chapter[]; current: number; cost: number | null; choice: number; onChoice: (stroops: number) => void;
  confidence: Confidence | null; questions: Question[] | null; reward: number; rewardSet: boolean; onReward: (v: number) => void;
  onHop: (all: boolean) => void; onAgain: () => void;
}) {
  const act = rec.result!.observations!.activity, sc = rec.result!.scenario, q = rec.result!.data_quality;
  const unit = unitOf(rec);
  // the number rolls from zero when the answer first appears
  const [landed, setLanded] = useState(false);
  useEffect(() => setLanded(true), []);
  const tweened = useTween(landed ? cost ?? 0 : 0, 650);
  const [typed, setTyped] = useState(String(reward));
  const [ticked, setTicked] = useState<Set<string>>(new Set());
  const [copied, setCopied] = useState("");
  useEffect(() => setTyped(String(reward)), [rec.id]);

  // "no total" is already said in the answer itself when there is no estimate
  const missing = missingItems(rec).filter((m) => cost !== null || !m.startsWith("No cost total"));
  const recorded = rec.request.label?.startsWith("RECORDED DEMO DATA");
  const saved = sc?.cost_parameters.account_acquisition_stroops_per_account ?? 0;
  const choices = PAYER_CHOICES.some((c) => c.stroops === saved) ? PAYER_CHOICES : [...PAYER_CHOICES, { stroops: saved, text: `cost ${xlm(saved)} each` }];
  const assumed = (confidence as { factors?: { assumed_parameters?: string[] } } | null)?.factors?.assumed_parameters?.length ?? 0;
  const moved = `${units(act.volume_stroops)} ${unit}`;
  const heading = act.payment_count === 1 ? "This payment could be reproduced for about" : `These ${act.payment_count.toLocaleString("en-US")} payments could be reproduced for about`;

  const ratio = cost && reward > 0 ? times(Math.round(reward * 1e7), cost) : null;
  const verdict = !(reward > 0) ? "Enter an amount above 0."
    : !cost ? ""
      : reward * 1e7 < cost * 0.95 ? "Less than it would cost to reproduce these payments."
        : reward * 1e7 <= cost * 1.05 ? "About the same as it would cost to reproduce these payments."
          : `About ${ratio} times what it would cost to reproduce these payments.`;

  const asked = questions ?? [];
  const done = asked.filter((x) => ticked.has(x.id)).length;

  function tick(id: string, on: boolean) {
    const next = new Set(ticked);
    if (on) next.add(id); else next.delete(id);
    setTicked(next);
    if (on) onHop(asked.every((x) => next.has(x.id)));
  }

  async function copy() {
    const parts = [
      `${rec.request.target} (${rec.request.network === "public" ? "Mainnet" : "Testnet"}): ${count(act.payment_count, "payment")}, ${moved}, from ${count(act.distinct_payers, "address", "addresses")}.`,
      cost === null ? "No cost estimate." : `Estimated cost to reproduce them under one plan: about ${xlm(cost)}.`,
      choice !== saved && cost !== null ? "That figure uses a different payer-account cost from the saved analysis." : "",
      rewardSet && reward > 0 ? `Reward considered: ${reward.toLocaleString("en-US")} XLM.` : "",
      missing.length ? `Incomplete: ${missing.join(" ")}` : "",
      "This is an estimate for one plan, not proof that the activity is fake.",
      asked.length ? `\nQuestions to ask:\n${asked.map((x, i) => `${i + 1}. [${ticked.has(x.id) ? "answered" : "open"}] ${plain(x.question)}`).join("\n")}` : "",
    ];
    try { await navigator.clipboard.writeText(parts.filter(Boolean).join(" ").replace(" \n", "\n")); setCopied("Copied"); }
    catch { setCopied("Copy failed"); }
    window.setTimeout(() => setCopied(""), 1600);
  }

  const warnings: ReactNode = (
    <>
      {recorded && <p className="small">Recorded data loaded without network access. It was not collected now. <a href={`#/analysis/${rec.id}/recorded`}>Which file is original</a></p>}
      {missing.length > 0 && <p className="small warn-text" role="alert"><b>Incomplete.</b> {missing.join(" ")}</p>}
    </>
  );

  return (
    <>
      {chapters.map((c, i) => {
        const props = { id: `chap-${c.kind}`, className: `chap step${i === current ? "" : " off"}`, "data-step": c.kind };
        if (c.kind === "answer") return (
          <section key={c.kind} {...props}>
            {cost === null ? (
              <>
                <h2>{count(act.payment_count, "payment")} moved {moved}</h2>
                <p className="lead">No cost estimate yet. {sc?.missing_inputs.length ? `Missing: ${sc.missing_inputs.map(label).join(", ")}.` : plain(rec.error ?? "There is not enough data to run the plan.")}</p>
                {sc && <a className="btn" href={`#/analysis/${rec.id}/what-if`}>Add assumptions</a>}
              </>
            ) : (
              <>
                <h2>{heading}</h2>
                <span className="num">{roundXlm(tweened)}</span>
                {sc?.scenario === "controlled_target" ? (
                  <fieldset className="pick">
                    <legend>If the payer accounts</legend>
                    {choices.map((o) => (
                      <label key={o.stroops}><input type="radio" name="payers" checked={choice === o.stroops} onChange={() => onChoice(o.stroops)} /><span>{o.text}</span></label>
                    ))}
                  </fieldset>
                ) : sc?.assumptions[0] && <p className="small">{plain(sc.assumptions[0].statement)}</p>}
                <p className="small">An estimate for one plan{confidence && <>, with <a href={`#/analysis/${rec.id}/confidence`} title={confidenceReason(confidence, assumed)}>{supportOf(confidence).toLowerCase()} support</a></>}. It does not show how these payments were made.</p>
              </>
            )}
            {q && q.coverage !== "complete" && <p className="small">These counts are a minimum: collection was incomplete.</p>}
            {warnings}
            <Next chapters={chapters} i={i} soft={cost === null} />
          </section>
        );
        if (c.kind === "reward") return (
          <section key={c.kind} {...props}>
            <h2><label htmlFor="rw">What would you pay them?</label></h2>
            <div className="rw">
              <input id="rw" inputMode="decimal" autoComplete="off" value={typed} onChange={(e) => {
                setTyped(e.target.value);
                const n = Number(e.target.value.replace(/,/g, "").trim());
                onReward(Number.isFinite(n) && n > 0 ? n : 0);
              }} />
              <b>XLM</b>
            </div>
            <input type="range" min="0" max="100" step="any" aria-label="Reward amount" aria-valuetext={`${reward} XLM`} value={toSlider(reward)} style={{ "--f": `${toSlider(reward)}%` } as CSSProperties}
              onChange={(e) => {
                const v = 10 ** (Number(e.target.value) / 25), m = 10 ** Math.max(0, Math.floor(Math.log10(v)) - 1);
                const rounded = Math.round(v / m) * m;
                setTyped(String(rounded));
                onReward(rounded);
              }} />
            <p className="lead" role="status">{verdict}</p>
            <Next chapters={chapters} i={i} soft />
          </section>
        );
        if (c.kind === "end") return (
          <section key={c.kind} {...props}>
            <h2>Ask before you pay</h2>
            {asked.length > 0 ? (
              <>
                <ul className="checks">
                  {asked.map((x) => <li key={x.id}><label><input type="checkbox" checked={ticked.has(x.id)} onChange={(e) => tick(x.id, e.target.checked)} />{plain(x.question)}</label></li>)}
                </ul>
                <p className="lead" role="status">{!done ? "Tick each question once you have an answer." : done === asked.length ? "All answered. You have what you need to decide." : `${done} of ${asked.length} answered.`}</p>
                <details className="tech"><summary>What each question is based on</summary>
                  <ol>{asked.map((x) => <li key={x.id}>{plain(x.observation)}</li>)}</ol>
                </details>
              </>
            ) : <p className="lead">{questions ? "There are no observations to base a question on." : "Loading questions"}</p>}
            <div className="row">
              <button type="button" className="btn" onClick={copy}>{copied || "Copy summary"}</button>
              <a className="link" href={`#/share/${rec.id}`}>Share link</a>
              <button type="button" className="btn soft" onClick={onAgain}>Analyze another address</button>
            </div>
          </section>
        );
        return (
          <section key={c.kind} {...props}>
            <h2>{c.title}</h2>
            <p className="lead">{c.lead}</p>
            <Next chapters={chapters} i={i} soft />
          </section>
        );
      })}
    </>
  );
}

