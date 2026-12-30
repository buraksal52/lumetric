import { useEffect, useLayoutEffect, useRef, useState, type KeyboardEvent } from "react";
import { api, isTerminal, type Analysis } from "../api/client";
import { routePart, TABS, type Tab } from "../copy";
import { Cost } from "./report/Cost";
import { Evidence } from "./report/Evidence";
import { Overview } from "./report/Overview";
import { Payments } from "./report/Payments";
import { ReportHeader } from "./report/ReportHeader";

const STAGES = ["queued", "collecting", "analyzing", "done"];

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

export function Report({ id, part }: { id: string; part?: string }) {
  const [rec, setRec] = useState<Analysis | null>(null);
  const [error, setError] = useState("");
  const { tab, section } = routePart(part);
  const [seen, setSeen] = useState<Set<Tab>>(new Set([tab]));
  if (!seen.has(tab)) setSeen(new Set([...seen, tab]));

  useEffect(() => {
    let stop = false, timer = 0;
    const load = () => api.get(id).then((r) => {
      if (stop) return;
      setRec(r); setError("");
      if (!isTerminal(r.status)) timer = window.setTimeout(load, 900);
    }, (e) => !stop && setError(e.message));
    load();
    return () => { stop = true; clearTimeout(timer); };
  }, [id]);

  const done = !!rec && isTerminal(rec.status);
  useSection(section, done);

  // The underline is one element that slides to the selected tab.
  const list = useRef<HTMLDivElement>(null);
  const [line, setLine] = useState({ left: 0, width: 0 });
  useLayoutEffect(() => {
    const measure = () => {
      const t = list.current?.querySelector<HTMLElement>("[aria-selected=true]");
      if (t) setLine({ left: t.offsetLeft, width: t.offsetWidth });
    };
    measure();
    void document.fonts?.ready.then(measure);
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [tab, done]);

  async function download() {
    try {
      const blob = new Blob([JSON.stringify(await api.evidence(id), null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `evidence-${id}.json`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) { setError((e as Error).message); }
  }

  const go = (t: Tab) => { location.hash = t === "overview" ? `/analysis/${id}` : `/analysis/${id}/${t === "cost" ? "cost" : t}`; };
  function keys(e: KeyboardEvent) {
    const i = TABS.findIndex((t) => t.id === tab);
    const next = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : e.key === "Home" ? 0 : e.key === "End" ? TABS.length - 1 : null;
    if (next === null) return;
    e.preventDefault();
    const t = TABS[(next + TABS.length) % TABS.length].id;
    go(t);
    document.getElementById(`tab-${t}`)?.focus();
  }

  if (!rec) return <main className="report">{error ? <p className="note error" role="alert">{error}</p> : <p className="loading">Loading analysis</p>}<a href="#/history">Back to history</a></main>;

  const stage = done ? 3 : STAGES.indexOf(rec.status);
  const panel = (t: Tab) => {
    if (t === "overview") return <Overview rec={rec} />;
    if (t === "payments") return <Payments rec={rec} />;
    if (t === "cost") return <Cost rec={rec} />;
    return <Evidence rec={rec} onDownload={download} />;
  };

  return (
    <main className="report">
      <ReportHeader rec={rec} onDownload={download} />
      {error && <p className="note error" role="alert">{error}</p>}
      {!done && <ol className="progress" aria-label="Progress">{STAGES.map((s, i) => <li key={s} className={i < stage ? "past" : i === stage ? "now" : ""}>{s}</li>)}</ol>}
      {done && (
        <>
          <div ref={list} className="tabs" role="tablist" aria-label="Result sections" onKeyDown={keys}>
            {TABS.map((t) => (
              <button key={t.id} id={`tab-${t.id}`} type="button" role="tab" aria-selected={t.id === tab} aria-controls={`panel-${t.id}`}
                tabIndex={t.id === tab ? 0 : -1} onClick={() => go(t.id)}>{t.label}</button>
            ))}
            <span className="tab-line" aria-hidden="true" style={{ transform: `translateX(${line.left}px)`, width: line.width }} />
          </div>
          {/* A visited tab stays mounted, so what was typed or compared there is not lost. */}
          {TABS.filter((t) => seen.has(t.id)).map((t) => (
            <div key={t.id} id={`panel-${t.id}`} role="tabpanel" aria-labelledby={`tab-${t.id}`} className="tabpanel" hidden={t.id !== tab}>{panel(t.id)}</div>
          ))}
        </>
      )}
    </main>
  );
}
