import { useEffect, useState } from "react";
import { api, type Question } from "../api/client";

export function FollowUpQuestions({ id }: { id: string }) {
  const [qs, setQs] = useState<Question[] | null>(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  useEffect(() => { api.questions(id).then((r) => setQs(r.questions), (e) => setError(e.message)); }, [id]);
  if (error) return <p className="note error">{error}</p>;
  if (!qs) return <p className="loading">Loading questions…</p>;
  if (!qs.length) return <p>No questions: there are no observations to base them on.</p>;
  const copy = () => navigator.clipboard.writeText(qs.map((q, i) => `${i + 1}. ${q.question}\n   (${q.observation})`).join("\n\n")).then(() => setCopied(true), () => setError("Copying was blocked by the browser."));
  return (
    <>
      <ol className="questions">{qs.map((q) => <li key={q.id}><p className="q">{q.question}</p><p className="hint">Based on: {q.observation}</p></li>)}</ol>
      <button className="btn secondary" onClick={copy}>{copied ? "Copied ✓" : "Copy all questions"}</button>
    </>
  );
}
