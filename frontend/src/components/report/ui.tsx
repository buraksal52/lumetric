import { useEffect, useId, useState, type ReactNode } from "react";
import { api } from "../../api/client";
import { plain } from "../../copy";
import { glossary, Help } from "../Help";

/** Load once per analysis; `data` is null until it arrives. */
export function useLoad<T>(load: () => Promise<T>, key: string) {
  const [state, set] = useState<{ data: T | null; error: string }>({ data: null, error: "" });
  useEffect(() => {
    let stop = false;
    load().then((data) => !stop && set({ data, error: "" }), (e) => !stop && set({ data: null, error: (e as Error).message }));
    return () => { stop = true; };
  }, [key]);
  return state;
}

export const useChecks = (id: string) => ({
  findings: useLoad(() => api.findings(id), id), signals: useLoad(() => api.signals(id), id),
});

/** A section: a heading, at most one "?" and its content. No card around it. */
export function Section({ id, title, help, children }: { id?: string; title: string; help?: string; children: ReactNode }) {
  return (
    <section id={id} className="sec" tabIndex={-1}>
      <h2>{title}{help && <Help k={help} />}</h2>
      {children}
    </section>
  );
}

/** A closed-by-default group. `id` lets an old section link open it. */
export function Fold({ id, summary, children, className = "" }: { id?: string; summary: ReactNode; children: ReactNode; className?: string }) {
  const [open, setOpen] = useState(false);
  return (
    <details id={id} className={`fold2 ${className}`} onToggle={(e) => setOpen((e.target as HTMLDetailsElement).open)}>
      <summary>{summary}</summary>
      <div className="fold-body">{open && children}</div>
    </details>
  );
}

/** A term with a short explanation on hover, keyboard focus or tap. */
export function Term({ k, children }: { k: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const id = useId();
  useEffect(() => { if (open && !text) glossary().then((g) => setText(g.entries[k]?.short ?? ""), () => undefined); }, [open, text, k]);
  return (
    <span className="term" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      <button type="button" aria-describedby={id} aria-expanded={open}
        onClick={() => setOpen(true)} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)}
        onKeyDown={(e) => e.key === "Escape" && setOpen(false)}>{children}</button>
      <span id={id} role="tooltip" className="tip" hidden={!open || !text}>{plain(text)}</span>
    </span>
  );
}

export const Loading = ({ error, what }: { error: string; what: string }) =>
  error ? <p className="note error" role="alert">{error}</p> : <p className="loading">Loading {what}</p>;
