// One continuous page for `#/` and `#/analysis/{id}`: home, reading, answer, one step per finding, reward,
// questions. The disc stage stays mounted through all of it.
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { api, isTerminal, type Analysis, type Confidence, type Findings, type Question, type Signals } from "../api/client";
import { Nav } from "../components/Nav";
import { reducedMotion } from "../components/motion";
import { useAnalysisForm } from "../components/useAnalysisForm";
import { mergeChecks, plain, routePart, TABS, type Tab } from "../copy";
import { short, units } from "../format";
import type { Scene, Stage as Engine } from "./engine";
import { Home } from "./Home";
import { describeScene, exampleScene, rateOf, resultScene, toDisc, unitOf } from "./scene";
import { Stage } from "./Stage";
import { REWARD_DEFAULT, Story, type Chapter } from "./Chapters";
import { paymentsOf, stepsOf } from "./story";
import { TabPages } from "./TabPages";

/** Reading never waits longer than this for the animation: fly away, drop, settle. */
const FLY_MS = 400, DROP_MS = 1100, SETTLE_MS = 450;

type Loaded = { rec: Analysis; findings: Findings | null; signals: Signals | null };
const hasAnswer = (r: Analysis) => r.status !== "failed" && (r.result?.observations?.activity.payment_count ?? 0) > 0;

/** Scroll to a section named in the URL and open it, once it has rendered. */
function useSection(section: string | null, ready: boolean) {
  useEffect(() => {
    if (!section || !ready) return;
    let tries = 0, timer = 0;
    const go = () => {
      const el = document.getElementById(section);
      if (!el) { if (tries++ < 20) timer = window.setTimeout(go, 100); return; }
      if (el instanceof HTMLDetailsElement) el.open = true;
      // Sections above may still be loading, so scroll again after they have settled.
      el.scrollIntoView();
      timer = window.setTimeout(() => el.scrollIntoView(), 400);
    };
    go();
    return () => clearTimeout(timer);
  }, [section, ready]);
}

export function Journey({ id, part }: { id?: string; part?: string }) {
  const form = useAnalysisForm();
  const engine = useRef<Engine | null>(null);
  const { tab, section } = routePart(part);
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [loadError, setLoadError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [ready, setReady] = useState("");
  const [dropped, setDropped] = useState(0);
  const [flying, setFlying] = useState(false);
  const flewAt = useRef(0);
  const [confidence, setConfidence] = useState<Confidence | null>(null);
  const [questions, setQuestions] = useState<Question[] | null>(null);
  const [choice, setChoice] = useState<number | null>(null);
  const [altered, setAltered] = useState<number | null>(null);
  const [choiceError, setChoiceError] = useState("");
  const [reward, setReward] = useState(REWARD_DEFAULT);
  const [rewardSet, setRewardSet] = useState(false);
  const [current, setCurrent] = useState(0);
  const progress = useRef<HTMLDivElement>(null);

  const rec = loaded && loaded.rec.id === id ? loaded.rec : null;
  const terminal = !!rec && isTerminal(rec.status);
  const deep = !!part; // a link to a tab or a section: show it without the opening animation

  // ---- the views ----
  const unanswered = terminal && !hasAnswer(rec);
  const view: "home" | "read" | "result" = form.busy ? "read"
    : !id || loadError ? "home"
      : unanswered && !deep ? "home"
        : terminal && (ready === id || deep) ? "result" : "read";
  const story = view === "result" && hasAnswer(rec!) && tab === "overview";
  const tabs = view === "result" && tab !== "overview";

  // ---- loading one analysis ----
  useEffect(() => {
    setLoadError(""); setReady(""); setDropped(0); setConfidence(null); setQuestions(null);
    setChoice(null); setAltered(null); setChoiceError(""); setCurrent(0); setRewardSet(false);
    if (!id) { setLoaded(null); return; }
    let stop = false, timer = 0;
    const load = () => api.get(id).then(async (r) => {
      if (stop) return;
      if (!isTerminal(r.status)) { setLoaded({ rec: r, findings: null, signals: null }); timer = window.setTimeout(load, 900); return; }
      const [findings, signals] = hasAnswer(r) ? await Promise.all([api.findings(id), api.signals(id)]).catch(() => [null, null]) : [null, null];
      if (stop) return;
      const saved = r.result?.decision?.reward_xlm_stroops;
      setReward(saved ? saved / 1e7 : REWARD_DEFAULT);
      setRewardSet(!!saved);
      setLoaded({ rec: r, findings, signals });
      if (!hasAnswer(r)) return;
      api.confidence(id).then((c) => !stop && setConfidence(c), () => undefined);
      api.questions(id).then((d) => !stop && setQuestions(d.questions), () => !stop && setQuestions([]));
    }, (e) => !stop && setLoadError((e as Error).message));
    load();
    return () => { stop = true; clearTimeout(timer); };
  }, [id, attempt]);

  // ---- the example discs fly away when reading starts ----
  const before = useRef(view);
  useEffect(() => {
    const from = before.current;
    before.current = view;
    if (view !== "read" || from !== "home" || reducedMotion()) return;
    flewAt.current = performance.now();
    setFlying(true);
    window.scrollTo(0, 0);
  }, [view]);
  useEffect(() => {
    if (!flying) return;
    const t = window.setTimeout(() => setFlying(false), FLY_MS);
    return () => clearTimeout(t);
  }, [flying]);
  useEffect(() => { if (view === "home") setFlying(false); }, [view]);

  // ---- each real payment drops in ----
  const discs = rec?.result?.observations ? paymentsOf(rec.result.observations.operations) : [];
  useEffect(() => {
    if (!terminal || !hasAnswer(rec!) || ready === id || form.busy) return;
    if (deep || reducedMotion()) { setDropped(discs.length); setReady(id!); return; }
    const timers: number[] = [];
    const wait = Math.max(0, flewAt.current + FLY_MS - performance.now());
    const each = Math.min(DROP_MS / discs.length, 300);
    discs.forEach((_, i) => timers.push(window.setTimeout(() => setDropped(i + 1), wait + i * each)));
    timers.push(window.setTimeout(() => setReady(id!), wait + discs.length * each + SETTLE_MS));
    return () => timers.forEach(clearTimeout);
  }, [terminal, rec?.id, form.busy]);

  // ---- the story ----
  const ops = rec?.result?.observations?.operations ?? [];
  const sc = rec?.result?.scenario;
  const saved = sc?.cost_parameters.account_acquisition_stroops_per_account ?? 0;
  const cost = altered ?? sc?.estimated_total_stroops ?? null;
  const chapters: Chapter[] = [];
  if (view === "result" && rec && hasAnswer(rec)) {
    const values: Record<string, Record<string, unknown>> = {};
    for (const x of [...(loaded!.findings?.findings ?? []), ...(loaded!.signals?.signals ?? [])]) values[x.id] = { ...values[x.id], ...x.values };
    chapters.push({ kind: "answer" });
    if (loaded!.findings && loaded!.signals) chapters.push(...stepsOf({ items: mergeChecks(loaded!.findings, loaded!.signals), ops, values }));
    if (cost !== null && rateOf(rec) !== null) chapters.push({ kind: "reward" });
    chapters.push({ kind: "end" });
  }
  const chapter = chapters[Math.min(current, chapters.length - 1)];

  function choose(stroops: number) {
    setChoice(stroops); setChoiceError("");
    if (stroops === saved) return setAltered(null);
    // what-if only: nothing is stored and the saved analysis does not change
    api.sensitivity(id!, { account_acquisition_stroops_per_account: stroops })
      .then((s) => setAltered(s.new.estimated_total_stroops), (e) => { setChoice(null); setChoiceError((e as Error).message); });
  }

  // which step is in view, and how far along the page is
  useEffect(() => {
    if (!story) return;
    const on = () => {
      const steps = [...document.querySelectorAll<HTMLElement>("[data-step]")];
      const line = window.innerHeight * (window.innerWidth <= 860 ? 0.66 : 0.5);
      const max = document.documentElement.scrollHeight - window.innerHeight;
      let i = 0;
      steps.forEach((s, n) => { if (s.getBoundingClientRect().top < line) i = n; });
      if (window.scrollY > max - 4 && max > 0) i = steps.length - 1;
      setCurrent(i);
      if (progress.current) progress.current.style.transform = `scaleX(${max > 0 ? Math.min(1, window.scrollY / max) : 0})`;
    };
    on();
    window.addEventListener("scroll", on, { passive: true });
    window.addEventListener("resize", on);
    return () => { window.removeEventListener("scroll", on); window.removeEventListener("resize", on); };
  }, [story, chapters.length]);

  useSection(section, view === "result");

  // ---- what the stage shows ----
  let scene: Scene;
  if (view === "home") scene = exampleScene();
  else if (view === "result" && chapter) scene = resultScene(rec!, chapter, cost, reward);
  else if (rec && terminal && dropped) scene = { mode: "pile", discs: discs.slice(0, dropped).map((p) => toDisc(p, unitOf(rec), rateOf(rec) ?? 1)), cost: null, reward: null };
  else scene = { mode: "pile", discs: [], cost: null, reward: null };
  // tabs hide the story; the stage keeps what it showed
  const kept = useRef(scene);
  if (!tabs) kept.current = scene;

  const shownDiscs = discs.slice(0, dropped);
  const read = shownDiscs.reduce((a, p) => ({ n: a.n + p.count, sum: a.sum + p.amount }), { n: 0, sum: 0 });

  // ---- messages that send the user back to the address field ----
  let notice = null;
  if (view === "home" && loadError) notice = (
    <p className="err" role="alert">The analysis could not be loaded. {loadError} <button type="button" className="link" onClick={() => setAttempt((n) => n + 1)}>Try again</button></p>
  );
  else if (view === "home" && unanswered) notice = rec.status === "failed" ? (
    <p className="err" role="alert">The analysis failed: {plain(rec.error ?? "no reason recorded")}. <button type="button" className="link" onClick={tryAgain}>Try again</button> · <a className="link" href={`#/analysis/${rec.id}/evidence`}>Full report</a></p>
  ) : (
    <p className="err" role="status">No payments to {short(rec.request.target)} were found in this period.{rec.result?.data_quality?.coverage !== "complete" && " Collection was incomplete, so this does not show there were none."} Try another address. <a className="link" href={`#/analysis/${rec.id}/evidence`}>Full report</a></p>
  );
  useEffect(() => {
    if (view !== "home" || !unanswered) return;
    form.set({ target: rec.request.target });
    document.getElementById("addr")?.focus();
  }, [view, unanswered, rec?.id]);

  function tryAgain() {
    api.create(rec!.request, crypto.randomUUID()).then((r) => { location.hash = `#/analysis/${r.id}`; }, (e) => setLoadError((e as Error).message));
  }

  const submit = () => {
    form.submit("hero").then((found) => { if (found.target) document.getElementById("addr")?.focus(); });
  };
  const example = () => { void form.submit("hero", form.fillExample()); };
  const again = () => { form.set({ target: "" }); location.hash = "#/"; window.setTimeout(() => document.getElementById("addr")?.focus(), 50); };

  const go = (t: Tab) => { window.scrollTo(0, 0); location.hash = t === "overview" ? `/analysis/${id}` : `/analysis/${id}/${t}`; };
  function keys(e: KeyboardEvent) {
    const i = TABS.findIndex((t) => t.id === tab);
    const next = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : e.key === "Home" ? 0 : e.key === "End" ? TABS.length - 1 : null;
    if (next === null) return;
    e.preventDefault();
    const t = TABS[(next + TABS.length) % TABS.length].id;
    go(t);
    document.getElementById(`tab-${t}`)?.focus();
  }

  const rate = rec ? rateOf(rec) : 1, unit = rec ? unitOf(rec) : "XLM";
  const caption = view === "home" ? (reducedMotion() ? "Example" : "Example. Pick one up and throw it.") : view === "result" ? "Areas drawn to scale" : "";

  return (
    <div className="journey-root" data-view={view}>
      <Nav />
      {view === "result" && rec && (
        <div className="tabbar">
          <div className="who" title={rec.request.target}>{rec.request.target.slice(0, 6)}…{rec.request.target.slice(-6)}</div>
          <div role="tablist" aria-label="Result" onKeyDown={keys}>
            {TABS.map((t) => (
              <button key={t.id} id={`tab-${t.id}`} type="button" role="tab" aria-selected={t.id === tab} aria-controls={t.id === "overview" ? "panel-overview" : `panel-${t.id}`}
                tabIndex={t.id === tab ? 0 : -1} onClick={() => go(t.id)}>{t.label}</button>
            ))}
          </div>
          {story && <div ref={progress} className="prog" aria-hidden="true" />}
        </div>
      )}

      <main className="journey" id="panel-overview" hidden={tabs || (view === "result" && !story)}>
        <div className="story">
          {view === "home" && <Home form={form} notice={notice} onSubmit={submit} onExample={example} />}
          {view === "read" && (
            <section className="chap" aria-live="polite">
              <h2>Reading payments</h2>
              <span className="num">{read.n.toLocaleString("en-US")}</span>
              <p className="lead">{units(read.sum)} {unit} so far</p>
            </section>
          )}
          {story && (
            <>
              <Story key={rec!.id} rec={rec!} chapters={chapters} current={current} cost={cost} choice={choice ?? saved} onChoice={choose}
                confidence={confidence} questions={questions} reward={reward} rewardSet={rewardSet}
                onReward={(v) => { setReward(v); setRewardSet(true); }} onHop={(all) => engine.current?.hop(all)} onAgain={again} />
              {choiceError && <p className="err" role="alert">{choiceError}</p>}
            </>
          )}
        </div>
        <Stage engine={engine} scene={kept.current} leaving={flying} caption={caption} label={describeScene(kept.current, unit, rate)} />
      </main>

      {view === "result" && rec && <TabPages key={rec.id} rec={rec} tab={tab} />}
    </div>
  );
}
